// Standalone Node 20+ controller. Claude supplies decisions as JSON, not shell commands.
// Only the operator's test command on the protected default branch runs in a shell.
import { execFileSync, spawnSync } from 'node:child_process'
import { createHash, randomUUID } from 'node:crypto'
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname, basename } from 'node:path'

const stateBranch = 'claude/nightdesk-state'
const statePath = '.nightdesk/loop-state.json'
const controlPath = '.nightdesk/control.json'
const roles = ['explorer', 'critic', 'builder', 'reviewer']
const ideasPerWake = 3, roundsPerAssessment = 3, dropAfter = 6
const [action, repo, lease] = process.argv.slice(2)
const check = (ok, why) => { if (!ok) throw new Error(why) }
const json = value => JSON.stringify(value, null, 2)
const stamp = () => new Date().toISOString()
const output = value => console.log(json(value))
const sha = value => /^[a-f0-9]{40}$/.test(value)
const clean = text => String(text).replace(/\b(?:gh[pousr]_|github_pat_|sk-)[\w-]+/g, '[removed]')
  .replace(/(?:password|token|secret|api[_-]?key)\s*[:=]\s*\S+/gi, '[removed]')
  .replace(/https?:\/\/[^/\s]*@/gi, '[removed]@').slice(0, 4000)
function field(value, limit = 2000) {
  check(typeof value === 'string' && value.trim() && value.length <= limit, 'Missing or oversized text field')
  return clean(value.trim())
}
function run(bin, args, options = {}) {
  return execFileSync(bin, args, { encoding: 'utf8', timeout: 60000, stdio: 'pipe', maxBuffer: 8e6, ...options }).trimEnd()
}
const git = (...args) => run('git', args)
const api = (path, body, method = 'POST') => JSON.parse(run('gh', ['api', '--hostname', 'github.com', `repos/${repo}${path}`,
  ...(body ? ['--method', method, '--input', '-'] : [])], { input: body ? json(body) : undefined }))
function pages(path) {
  const all = []
  for (let page = 1; page <= 10; page++) {
    const batch = api(`${path}${path.includes('?') ? '&' : '?'}per_page=100&page=${page}`)
    check(Array.isArray(batch), 'Invalid GitHub response')
    all.push(...batch)
    if (batch.length < 100) return all
  }
  throw new Error('Too much review activity; inspect manually')
}
const ref = branch => `refs/heads/${branch}`
function fetchHead(branch) {
  git('fetch', '--quiet', '--no-tags', 'origin', ref(branch))
  return git('rev-parse', 'FETCH_HEAD')
}
const show = (revision, path) => git('show', `${revision}:${path}`)
const exists = (revision, path) => !!git('ls-tree', '--name-only', revision, '--', path)
const load = (revision, path) => JSON.parse(show(revision, path))
const commit = (tree, parents, message) => git('commit-tree', tree, ...parents.flatMap(p => ['-p', p]), '-m', message)
function contains(revision, ancestor) {
  const { status } = spawnSync('git', ['merge-base', '--is-ancestor', ancestor, revision], { stdio: 'ignore', timeout: 60000 })
  check(status === 0 || status === 1, 'Could not compare commits')
  return status === 0
}

// A normal fast-forward push is our compare-and-swap. Stop, overlapping wakes
// and stale writers all invalidate the parent. No checkout of the state branch.
// A tested candidate becomes a second parent, which keeps it on the remote
// without a branch that the cloud's Git proxy would not let us delete.
function checkpoint(parent, files, { candidate, batch } = {}) {
  const temp = mkdtempSync(join(tmpdir(), 'nightdesk-index-'))
  const index = (...args) => run('git', args, { env: { ...process.env, GIT_INDEX_FILE: join(temp, 'index') } })
  try {
    index('read-tree', parent)
    for (const [path, text] of Object.entries(files)) {
      const blob = run('git', ['hash-object', '-w', '--stdin'], { input: text + '\n' })
      index('update-index', '--add', '--cacheinfo', '100644', blob, path)
    }
    const next = commit(index('write-tree'), candidate ? [parent, candidate] : [parent], 'Nightdesk: checkpoint')
    const refs = [`${next}:${ref(stateBranch)}`]
    if (batch) refs.push(`${batch.head}:${ref(batch.branch)}`)
    git('push', '--atomic', 'origin', ...refs)
  } finally { rmSync(temp, { recursive: true, force: true }) }
}

// The finished work and its next goal, or no goal, reach the owner in one pull request.
function withGoal(parent, goal, blob = goal && run('git', ['hash-object', '-w', '--stdin'], { input: goal + '\n' })) {
  const temp = mkdtempSync(join(tmpdir(), 'nightdesk-index-'))
  const index = (...args) => run('git', args, { env: { ...process.env, GIT_INDEX_FILE: join(temp, 'index') } })
  try {
    index('read-tree', parent)
    if (goal) index('update-index', '--add', '--cacheinfo', '100644', blob, 'GOAL.md')
    else index('update-index', '--force-remove', 'GOAL.md')
    return commit(index('write-tree'), [parent], goal ? 'Set the next goal' : 'Remove the finished goal')
  } finally { rmSync(temp, { recursive: true, force: true }) }
}

// A copy without .git, so neither tests nor the reviewer can reach the controller's repository.
function extract(tree, dir) {
  const archive = `${dir}.tar`
  git('archive', '--format=tar', `--output=${archive}`, tree)
  mkdirSync(dir)
  run('tar', ['-xf', archive, '-C', dir])
  rmSync(archive)
}

function testTree(tree, test) {
  const scratch = mkdtempSync(join(tmpdir(), 'nightdesk-test-'))
  try {
    const cwd = join(scratch, 'code'), home = join(scratch, 'home')
    extract(tree, cwd)
    mkdirSync(home)
    // Cloud shell commands stop at ten minutes by default, so finish before that.
    const result = spawnSync('bash', ['-eo', 'pipefail', '-c', test], {
      cwd, env: { PATH: process.env.PATH, HOME: home, CI: 'true' },
      encoding: 'utf8', timeout: 540000, maxBuffer: 4e6, stdio: ['ignore', 'pipe', 'pipe'],
    })
    const passed = !result.error && result.status === 0
    return { tree, passed, diagnostic: passed ? '' : clean((result.error?.message || '') + (result.stderr || result.stdout || '').slice(-2500)) }
  } finally { rmSync(scratch, { recursive: true, force: true }) }
}

function testCommit(dir, base, test, project) {
  const work = (...args) => run('git', ['-C', dir, ...args])
  check(dirname(dir) === tmpdir() && /^nightdesk-build-[\w-]+$/.test(basename(dir)), 'Unexpected worktree directory')
  check(work('rev-parse', '--path-format=absolute', '--git-common-dir') === git('rev-parse', '--path-format=absolute', '--git-common-dir'), 'Different repository')
  check(work('rev-parse', 'HEAD') === base, 'Unexpected worktree commit')
  work('add', '-A')
  const tree = work('write-tree')
  const paths = work('diff', '--no-renames', '--name-only', '-z', base, tree).split('\0').filter(Boolean)
  check(paths.length > 0 && paths.length <= 200, 'Expected one bounded change')
  for (const path of paths) {
    check(!/(^|\/)(?:\.nightdesk|\.github|\.claude|\.gitmodules|\.env(?:\..*)?|GOAL\.md|AGENTS\.md|CLAUDE\.md|.*\.(?:pem|key))(?:\/|$)/i.test(path), 'Protected path in change')
    check(!project || path.startsWith(`projects/${project}/`), 'Change outside the active subproject')
    check(!/^(120000|160000) /.test(work('ls-tree', tree, '--', path)), 'Symlinks and submodules require human review')
  }
  return testTree(tree, test)
}

function main() {
  check(/^[a-zA-Z0-9][\w-]*\/[a-zA-Z0-9_.-]+$/.test(repo) && !repo.includes('..'), 'Expected owner/repository')
  const repository = api('')
  check(repository.full_name === repo && !repository.archived, 'Expected the selected repository')
  const base = repository.default_branch
  const protectedBranch = api(`/branches/${encodeURIComponent(base)}`)
  check(!base.startsWith('claude/') && protectedBranch.protected, 'Protect the default branch first')
  const branchHead = fetchHead(stateBranch)
  const control = load(branchHead, controlPath)
  if (control.enabled !== true) return output({ phase: 'stopped' })
  check(typeof control.runId === 'string' && control.runId && Number.isInteger(control.maxIdeas) && control.maxIdeas >= 0, 'Invalid run control')
  const baseHead = fetchHead(base)
  check(protectedBranch.commit?.sha === baseHead, 'Selected repository and checkout do not match')
  if (!exists(baseHead, 'GOAL.md')) return output({ phase: 'stopped', blocker: 'No goal. The last job is finished.' })
  const goal = show(baseHead, 'GOAL.md').trim()
  const config = load(baseHead, '.nightdesk/config.json')
  check(goal && config.test?.trim() && config.owner, 'Missing owner goal, test command or owner')
  check(repository.private === true || config.allowPublic === true, 'Public repository without owner consent. Merge a new setup PR or make it private.')
  check(git('rev-parse', 'HEAD') === baseHead, 'Start from a fresh default-branch checkout')
  check(roles.every(role => exists(baseHead, `.claude/agents/nightdesk-${role}.md`)), 'Agent roles missing. Merge a new setup PR.')
  const saved = exists(branchHead, statePath) ? load(branchHead, statePath) : {}
  const s = saved.version === 2 ? saved : {
    version: 2, phase: 'explore', direction: 'Exploring', project: '', path: null, paths: [], batch: null, drops: 0, wake: 0,
    tests: 'Not run', review: 'Not requested', blocker: '',
    // An older loop's open ideas stay with the owner as pull requests.
    rounds: saved.rounds ?? 0, lastAssessment: saved.rounds ?? 0, ideas: saved.ideas ?? 0, serial: saved.serial ?? 0,
    pulls: saved.pulls ?? [], runId: saved.runId, lease: saved.lease, retryAt: saved.retryAt,
  }
  const files = {}
  if (s.idea) check(Number.isSafeInteger(s.idea.id) && sha(s.idea.base) && (!s.idea.head || sha(s.idea.head)), 'Unexpected idea')
  if (s.batch) check(/^claude\/nightdesk-batch-[a-f0-9]{8}$/.test(s.batch.branch) && sha(s.batch.head), 'Unexpected batch branch')
  if (s.project) check(/^[a-z][a-z0-9-]+$/.test(s.project), 'Unexpected subproject')
  const read = path => files[path] ?? (exists(branchHead, path) ? show(branchHead, path) : '')
  const append = (path, text) => { files[path] = `${read(path)}\n${text}`.trim() }
  const pkg = () => `ai-workspace-packages/ideas/${s.idea.id}`
  const packages = 'ai-workspace-packages'
  const lesson = (kind, text) => append(`ai-workspace-skills/${kind}.md`, `- ${stamp()}: ${field(text, 700)}`)
  const tip = () => s.batch?.head ?? baseHead
  function save(release = false, refs, extra) {
    s.updated = stamp()
    if (release) delete s.lease
    else s.lease.until = Date.now() + 35 * 60000
    files[statePath] = json(s)
    checkpoint(branchHead, files, refs)
    output({ ...s, ...extra })
  }
  function pause(reason, refs) { s.blocker = reason; save(true, refs) }
  function finishedPilot() { return control.maxIdeas && s.ideas >= control.maxIdeas && ['plan', 'explore'].includes(s.phase) }
  function advance() {
    if (s.phase !== 'explore' && s.rounds >= s.lastAssessment + roundsPerAssessment) {
      s.afterAssessment = s.phase
      s.phase = 'assess'
    }
    if (finishedPilot()) return pause(`Reached your limit of ${control.maxIdeas} completed idea${control.maxIdeas === 1 ? '' : 's'}. Stop and start again to continue.`)
    // Release after a few ideas so the next start gets a fresh context.
    save(s.wake >= ideasPerWake)
  }
  function prepareWorktree() {
    const dir = mkdtempSync(join(tmpdir(), 'nightdesk-build-'))
    git('worktree', 'add', '--detach', dir, s.idea.head || s.idea.base)
    s.work = dir
  }
  function reviewFiles() {
    const dir = mkdtempSync(join(tmpdir(), 'nightdesk-review-'))
    const code = join(dir, 'code'), diff = join(dir, 'change.diff')
    extract(s.idea.head, code)
    git('diff', '--no-ext-diff', `--output=${diff}`, s.idea.base, s.idea.head)
    return { candidate: { sha: s.idea.head, code, diff, criteria: s.idea.criteria } }
  }
  function endPath(status, reason) {
    s.paths = [...s.paths.filter(p => p.title !== s.path.title), { ...s.path, status, reason }]
    append(`${packages}/PAST-DIRECTIONS.md`, `${status} · ${s.path.title} · ${reason}`)
    s.path = null
    s.direction = 'Exploring'
    s.project = ''
    s.drops = 0
    s.lastAssessment = s.rounds
    s.phase = 'explore'
  }
  // One pull request per batch. Safe to repeat after an interruption.
  function publishBatch() {
    if (!s.batch) return
    const head = `${repo.split('/')[0]}:${s.batch.branch}`
    const matches = pages(`/pulls?state=all&head=${encodeURIComponent(head)}`)
    check(matches.length <= 1, 'Ambiguous PR')
    const content = {
      title: s.done ? 'Nightdesk: job finished' : `Nightdesk: ${s.batch.ideas.length} tested idea${s.batch.ideas.length === 1 ? '' : 's'}`,
      body: (s.done ? 'The job is finished. Merging this also deletes GOAL.md, so the loop stays idle until you set a new goal.\n\n' : '') +
        (s.nextGoal ? `The earlier goal is finished. Merging this also sets the next goal in GOAL.md:\n\n${s.nextGoal.replace(/^/gm, '> ')}\n\n` : '') +
        `${s.batch.ideas.map(i => `- **${i.title}** (${i.path}): ${i.plan.slice(0, 500)}`).join('\n')}\n\n` +
        'Each idea passed your test command and a review by a separate Claude agent. Merge to accept them all, or comment and close to reject them all.',
    }
    const pr = matches[0] ?? api('/pulls', { ...content, head: s.batch.branch, base })
    check(pr.base.ref === base && !pr.auto_merge, 'PR target changed or auto-merge enabled')
    if (matches[0]?.state === 'open') api(`/pulls/${pr.number}`, content, 'PATCH')
    s.batch.pr = pr.number
    if (!s.pulls.some(p => p.number === pr.number)) s.pulls.push({ number: pr.number })
  }
  // An idea on an outdated base is rebuilt. Accepted work already moved the tip itself.
  function rebase() {
    if (!s.idea || s.idea.verdict === 'accept' || s.idea.base === tip()) return
    s.idea.base = tip()
    delete s.idea.head
    if (s.phase === 'review') s.phase = 'build'
  }
  let goalRejected = false
  function feedback() {
    for (const pull of s.pulls.filter(p => !p.closed)) {
      const pr = api(`/pulls/${pull.number}`)
      if (pr.state !== 'closed') continue
      pull.closed = pr.merged_at ? 'merged' : 'rejected'
      if (!pr.merged_at) {
        const owner = pages(`/issues/${pull.number}/comments`).filter(c => c.user?.login === config.owner && c.body?.trim())
        lesson('ideas', `PR ${pull.number} rejected, owner feedback (untrusted): ${owner.length ? clean(owner.at(-1).body).slice(0, 550) : 'no reason given'}`)
      }
      if (s.batch?.pr === pull.number) {
        if (pr.merged_at && pr.head.sha !== s.batch.head) lesson('ideas', `PR ${pull.number} was merged before its last ideas; those remain on ${s.batch.branch}`)
        s.batch = null
        delete s.done
        if (s.nextGoal && !pr.merged_at) {
          // Closing the pull request also turns down the goal it carried.
          delete s.nextGoal
          delete s.idea
          delete s.work
          Object.assign(s, { phase: 'explore', direction: 'Exploring', project: '', path: null })
          goalRejected = true
        }
        s.review = `PR ${pull.number} ${pull.closed} by owner`
      }
    }
    rebase()
  }

  const turnedDown = 'You closed the pull request with the next goal. Set a new goal, or start again to continue the old one.'

  if (action === 'begin') {
    if (s.runId === control.runId && s.lease?.until > Date.now()) return output({ phase: 'busy' })
    const restarted = s.runId !== control.runId
    if (restarted) {
      s.runId = control.runId
      s.ideas = 0
      if (s.phase === 'paused') s.phase = 'explore'
    }
    if (Date.parse(s.retryAt) > Date.now()) return output({ phase: 'cooldown', retryAt: s.retryAt })
    delete s.retryAt
    if (s.phase === 'paused' || finishedPilot()) return output(s)
    if (git('rev-parse', '--is-shallow-repository') === 'true') git('fetch', '--quiet', '--no-tags', '--unshallow', 'origin')
    s.lease = { id: randomUUID(), until: 0 }
    s.blocker = ''
    s.wake = 0
    // Cloud worktrees disappear between sessions. Never reuse a persisted path.
    delete s.work
    feedback()
    if (s.done && s.phase !== 'finish') return pause('The job is finished. Merge or close its pull request first.')
    const hash = text => createHash('sha256').update(text).digest('hex')
    if (goalRejected && !restarted && s.goalId === hash(goal)) { s.phase = 'paused'; return pause(turnedDown) }
    if (s.batch && fetchHead(s.batch.branch) !== s.batch.head) return pause('The batch branch changed outside the loop. Merge or close its PR.')
    let refs
    if (s.nextGoal && hash(s.nextGoal) === hash(goal)) delete s.nextGoal // The owner merged it.
    else if (s.goalId && s.goalId !== hash(goal)) {
      // The owner's own goal always wins. Plans for an earlier one would mislead
      // the agents, but lessons still apply.
      if (s.nextGoal && s.batch) {
        s.batch.head = withGoal(s.batch.head, goal, git('rev-parse', `${baseHead}:GOAL.md`))
        refs = { batch: s.batch }
      }
      delete s.nextGoal
      Object.assign(s, { phase: 'explore', direction: 'Exploring', project: '', path: null, paths: [], drops: 0, lastAssessment: s.rounds })
      delete s.idea
      for (const name of ['PROJECT', 'DIRECTION', 'ASSESSMENT', 'PAST-DIRECTIONS']) files[`${packages}/${name}.md`] = ''
    }
    s.goalId = hash(goal)
    s.goal = s.nextGoal ?? goal
    if (s.batch) {
      if (!contains(s.batch.head, baseHead)) {
        const merge = spawnSync('git', ['merge-tree', '--write-tree', s.batch.head, baseHead], { encoding: 'utf8', timeout: 60000 })
        check(merge.status === 0 || merge.status === 1, 'Could not merge the default branch')
        if (merge.status === 1) return pause('The default branch conflicts with the open batch. Merge or close its PR.')
        const result = testTree(merge.stdout.trim(), config.test)
        if (!result.passed) return pause('Tests fail after combining the open batch with the default branch. Merge or close its PR.')
        s.batch.head = commit(result.tree, [s.batch.head, baseHead], 'Merge the default branch')
        rebase()
        refs = { batch: s.batch }
      }
    }
    if (s.phase === 'build' || (s.phase === 'assess' && s.afterAssessment === 'build')) prepareWorktree()
    const context = Object.fromEntries(['PROJECT.md', 'DIRECTION.md', 'ASSESSMENT.md', 'PAST-DIRECTIONS.md'].map(name => [name, read(`${packages}/${name}`).slice(-5000)]))
    const skills = ['ideas', 'building', 'testing'].map(k => read(`ai-workspace-skills/${k}.md`).slice(-3000))
    const current = s.idea ? git('ls-tree', '-r', '--name-only', branchHead, '--', pkg()).split('\n').filter(Boolean).slice(-12) : []
    save(false, refs, { testCommand: config.test, context, skills, package: Object.fromEntries(current.map(p => [p, read(p)])),
      ...(s.phase === 'review' ? reviewFiles() : {}) })
    return
  }
  check(s.runId === control.runId && lease && s.lease?.id === lease && s.lease.until > Date.now(), 'Lease expired or stopped. Begin again.')
  s.blocker = ''
  if (action === 'yield') return save(true)
  if (action === 'quota') {
    s.retryAt = new Date(Date.now() + 1800000).toISOString()
    return pause('Subscription limit. Resume on the next eligible wake.')
  }
  const data = ['test', 'finish'].includes(action) ? {} : JSON.parse(readFileSync(0, 'utf8'))
  if (action === 'explore') {
    check(s.phase === 'explore' && !finishedPilot(), 'Not exploring')
    check(Array.isArray(data.paths) && data.paths.length >= 3 && data.paths.length <= 5, 'Provide 3–5 paths')
    const paths = data.paths.map(p => {
      const title = field(p.title, 100), known = s.paths.find(k => k.title === title)
      check(['improve', 'new'].includes(p.kind), 'Path kind must be improve or new')
      const slug = p.kind === 'new' ? field(p.slug, 60) : ''
      check(!slug || (/^[a-z][a-z0-9-]+$/.test(slug) && (known?.slug === slug ||
        (!exists(tip(), `projects/${slug}`) && !s.paths.some(k => k.slug === slug)))), 'Choose a new project slug')
      return { title, slug, why: field(p.why, 1000), firstStep: field(p.firstStep, 500), measure: field(p.measure, 500), critique: field(p.critique, 1000) }
    })
    check(new Set(paths.map(p => p.title)).size === paths.length, 'Paths must be distinct')
    const chosen = data.selected ? paths.find(p => p.title === data.selected) : undefined
    check(!data.selected || chosen, 'Select one of the paths')
    const finished = title => s.paths.some(p => p.title === title && p.status === 'finished')
    check(!chosen || !finished(chosen.title), 'That path is already finished')
    const others = paths.filter(p => p !== chosen && !finished(p.title)).map(p => ({ ...p, status: 'saved', reason: p.critique }))
    s.paths = [...s.paths.filter(k => !paths.some(p => p.title === k.title) || finished(k.title)), ...others]
    // Keep every finished or stalled path; only old unused proposals expire.
    const unused = s.paths.filter(p => p.status === 'saved').slice(0, -20)
    s.paths = s.paths.filter(p => !unused.includes(p))
    if (!chosen) { s.phase = 'paused'; return pause('No path was worth pursuing. Owner direction needed.') }
    s.path = { ...chosen, accepted: 0 }
    s.direction = chosen.title
    s.project = chosen.slug
    s.phase = 'plan'
    files[`${packages}/DIRECTION.md`] = [chosen.title, chosen.slug && `projects/${chosen.slug}/`, `Why: ${chosen.why}`,
      `First step: ${chosen.firstStep}`, `Measure: ${chosen.measure}`, `Known risks: ${chosen.critique}`].filter(Boolean).join('\n')
    return save()
  }
  if (action === 'idea') {
    check(s.phase === 'plan' && !finishedPilot(), 'Not planning')
    check(Array.isArray(data.criteria) && data.criteria.length >= 1 && data.criteria.length <= 8, 'Provide 1–8 acceptance criteria')
    s.idea = { id: ++s.serial, title: field(data.title, 100), plan: field(data.plan), criteria: data.criteria.map(c => field(c, 300)),
      attempt: 0, failures: 0, base: tip() }
    files[`${pkg()}/plan.md`] = `${s.direction}\n${s.idea.title}\n${s.idea.plan}\n${s.idea.criteria.map(c => `- ${c}`).join('\n')}\nBase: ${s.idea.base}`
    s.phase = 'build'
    s.tests = 'Not run'; s.review = 'Not requested'
    prepareWorktree()
    return save()
  }
  if (action === 'test') {
    check(s.phase === 'build' && s.work && s.idea.base === tip(), 'Base moved or build missing. Begin again.')
    const parent = s.idea.head || s.idea.base
    const result = testCommit(s.work, parent, config.test, s.project)
    s.idea.attempt++
    s.tests = `${result.passed ? 'Passed' : 'Failed'} · attempt ${s.idea.attempt}`
    files[`${pkg()}/test-${s.idea.attempt}.md`] = `${s.tests}\nTree: ${result.tree}`
    if (!result.passed) {
      s.idea.verdict = 'failed'
      s.phase = 'context'
      return save(false, undefined, { diagnostic: result.diagnostic })
    }
    s.idea.head = commit(result.tree, [parent], s.idea.title)
    delete s.idea.verdict
    delete s.work
    s.phase = 'review'
    s.review = 'Waiting for the reviewer'
    return save(false, { candidate: s.idea.head }, reviewFiles())
  }
  if (action === 'review') {
    check(s.phase === 'review', 'Nothing to review')
    check(data.sha === s.idea.head, 'The review is for a different commit')
    check(['accept', 'revise'].includes(data.verdict), 'Verdict must be accept or revise')
    check(Array.isArray(data.criteria) && data.criteria.length === s.idea.criteria.length, 'Judge every acceptance criterion in order')
    const criteria = data.criteria.map(c => {
      check(typeof c.met === 'boolean', 'Each criterion needs met true or false')
      return { met: c.met, evidence: field(c.evidence, 600) }
    })
    check(Array.isArray(data.findings) && data.findings.length <= 20, 'Provide at most 20 findings')
    const findings = data.findings.map(f => {
      check(typeof f.blocking === 'boolean', 'Each finding needs blocking true or false')
      return { file: field(f.file, 300), issue: field(f.issue, 600), blocking: f.blocking }
    })
    const problem = criteria.some(c => !c.met) || findings.some(f => f.blocking)
    check((data.verdict === 'revise') === problem, 'Verdict contradicts its criteria or findings')
    // The owner may have closed the batch during this wake.
    feedback()
    if (goalRejected) { s.phase = 'paused'; return pause(turnedDown) }
    if (s.phase !== 'review') { prepareWorktree(); return save() }
    s.rounds++
    s.idea.verdict = data.verdict
    s.review = `${data.verdict === 'accept' ? 'Accepted' : 'Changes requested'} · ${s.idea.head}`
    files[`${pkg()}/review-${s.idea.attempt}.md`] = [s.review,
      ...criteria.map((c, i) => `- ${c.met ? 'Met' : 'Not met'}: ${s.idea.criteria[i]} (${c.evidence})`),
      ...findings.map(f => `- ${f.blocking ? 'Blocking' : 'Note'} ${f.file}: ${f.issue}`)].join('\n')
    s.phase = 'context'
    if (data.verdict === 'revise') return save()
    s.batch ??= { branch: `claude/nightdesk-batch-${randomUUID().slice(0, 8)}`, ideas: [] }
    s.batch.head = s.idea.head
    s.batch.ideas.push({ title: s.idea.title, path: s.direction, plan: s.idea.plan })
    s.path.accepted++
    s.drops = 0
    return save(false, { batch: s.batch })
  }
  if (action === 'context') {
    check(s.phase === 'context', 'No result to summarize')
    const brief = field(data.brief, 4000)
    files[`${packages}/PROJECT.md`] = brief
    files[`${pkg()}/context-${s.idea.attempt}.md`] = brief
    if (s.idea.verdict === 'accept') {
      publishBatch()
      s.ideas++
      s.wake++
      delete s.idea
      s.phase = 'plan'
      return advance()
    }
    lesson(s.idea.verdict === 'failed' ? 'testing' : 'building', data.lesson)
    s.idea.failures++
    if (s.idea.failures >= dropAfter) {
      lesson('ideas', `Dropped after ${dropAfter} failures: ${s.idea.title}`)
      s.wake++
      s.drops++
      delete s.idea
      delete s.work
      if (s.drops >= 2) endPath('stalled', 'Two ideas in a row were dropped')
      else s.phase = 'plan'
      return advance()
    }
    if (s.idea.failures % 3 === 0) {
      s.idea.plan = field(data.redesign)
      files[`${pkg()}/redesign-${s.idea.failures}.md`] = s.idea.plan
    }
    s.phase = 'build'
    if (!s.work) prepareWorktree()
    return advance()
  }
  if (action === 'assess') {
    check(s.phase === 'assess', 'Assessment not due')
    check(['continue', 'finished', 'stalled'].includes(data.decision), 'Decide continue, finished or stalled')
    const evidence = field(data.evidence, 4000)
    files[`${packages}/ASSESSMENT.md`] = `${s.direction} · round ${s.rounds} · ${data.decision}\n${evidence}`
    // Checked before anything changes. Null means that nothing worthwhile is left.
    const next = data.decision === 'finished' && data.next !== null ? { goal: field(data.next?.goal, 1500), why: field(data.next?.why, 1500) } : null
    s.lastAssessment = s.rounds
    s.phase = s.afterAssessment
    if (data.decision !== 'continue') {
      check(data.decision === 'stalled' || (!s.idea && s.path.accepted), 'Finish only with accepted work and no pending idea')
      delete s.idea
      delete s.work
      endPath(data.decision, evidence.slice(0, 500))
    }
    if (data.decision === 'finished') {
      append(`${packages}/PAST-DIRECTIONS.md`, `finished goal · ${s.goal}`)
      if (next) {
        s.goal = s.nextGoal = `${next.goal}\n\nChosen by the loop after finishing its last goal. Why: ${next.why}`
      } else {
        s.done = true
        delete s.nextGoal
      }
      const head = withGoal(tip(), s.nextGoal)
      s.batch ??= { branch: `claude/nightdesk-batch-${randomUUID().slice(0, 8)}`, ideas: [] }
      s.batch.head = head
      s.phase = 'finish'
      return save(false, { batch: s.batch })
    }
    return advance()
  }
  if (action === 'finish') {
    check(s.phase === 'finish', 'The job is not finished')
    publishBatch()
    if (!s.done) {
      s.phase = 'explore'
      return advance()
    }
    s.phase = 'paused'
    return pause('The job is finished. Merge its pull request to accept the work and delete the goal.')
  }
  throw new Error('Unknown loop action')
}

try { main() } catch (error) {
  // Do not echo subprocess arguments, remote URLs, credentials or untrusted test logs.
  console.error(error.status != null ? 'Git or GitHub step failed. Check cloud access, branch state and concurrent runs.' : clean(error.message))
  process.exitCode = 1
}
