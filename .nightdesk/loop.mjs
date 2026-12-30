// Standalone Node 20+ controller. Claude supplies decisions as JSON, not shell commands.
// Only the operator's test command on the protected default branch runs in a shell.
import { execFileSync, spawnSync } from 'node:child_process'
import { createHash, randomUUID } from 'node:crypto'
import { copyFileSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname, basename } from 'node:path'

const stateBranch = 'claude/nightdesk-state'
// Holds GOAL.md, so the owner can change it from anywhere without a merge. An optional
// file BRANCH names the branch that this task's work belongs to.
const goalBranch = 'goal'
const statePath = '.nightdesk/loop-state.json'
const controlPath = '.nightdesk/control.json'
const chosenByLoop = 'Chosen by the loop after finishing its last goal.'
const candidateDir = 'candidate'
const documentPath = 'ai-workspace-packages/document.pdf'
const roles = ['explorer', 'critic', 'builder', 'reviewer', 'checker']
// Effort follows the difficulty of the idea. Judging never drops below medium, because
// nobody checks the judges. Without a model, an agent uses the one in its own file.
const levels = ['easy', 'normal', 'hard']
const effortFor = {
  easy: { builder: { model: 'sonnet', effort: 'low' }, reviewer: { effort: 'medium' }, checker: { effort: 'medium' } },
  normal: { builder: { model: 'sonnet', effort: 'medium' }, reviewer: { effort: 'medium' }, checker: { effort: 'medium' } },
  hard: { builder: { model: 'opus', effort: 'high' }, reviewer: { effort: 'high' }, checker: { effort: 'high' } },
}
const ideasPerWake = 3, roundsPerAssessment = 3, dropAfter = 6
// Above this size, the check of a whole batch reads in full only what is new since the last one.
const longDiff = 60000
const [action, repo, lease] = process.argv.slice(2)
const check = (ok, why) => { if (!ok) throw new Error(why) }
const json = value => JSON.stringify(value, null, 2)
const stamp = () => new Date().toISOString()
// Everything printed stays in the lead's context for the rest of the start, so print little, without indentation.
const output = value => console.log(JSON.stringify(value))
// The latest part of a text, from the start of a line.
const tail = (text, limit) => text.length <= limit ? text : text.slice(-limit).replace(/^[^\n]*\n/, '')
// Agents read these files with a tool that can cut very long lines.
const sheet = parts => Object.entries(parts).filter(([, v]) => v != null && v.length !== 0)
  .map(([name, v]) => `## ${name}\n${Array.isArray(v) ? v.map((x, i) => `${i + 1}. ${x}`).join('\n') : v}`)
  .join('\n\n').replace(/([^\n]{1000,1500}) /g, '$1\n') + '\n'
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
const onRemote = branch => !!git('ls-remote', '--heads', 'origin', ref(branch))
function readGoal() {
  if (!onRemote(goalBranch)) return {}
  const id = fetchHead(goalBranch)
  // An empty or missing file falls back to the default branch instead of stopping the loop.
  const goal = exists(id, 'GOAL.md') ? show(id, 'GOAL.md').trim().slice(0, 20000) : ''
  const branch = exists(id, 'BRANCH') ? show(id, 'BRANCH').trim() : ''
  return { steer: goal ? { id, goal } : undefined, branch }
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
// The state branch must never share history with the default branch: merging it
// would then delete the owner's files. So a tested candidate is kept as a folder
// here, not as a parent, and its commit is made again when a later start needs it.
function checkpoint(parent, files, { candidate, batch } = {}) {
  const temp = mkdtempSync(join(tmpdir(), 'nightdesk-index-'))
  const index = (...args) => run('git', args, { env: { ...process.env, GIT_INDEX_FILE: join(temp, 'index') } })
  try {
    index('read-tree', parent)
    for (const [path, content] of Object.entries(files)) {
      const blob = content.file ? run('git', ['hash-object', '-w', '--no-filters', '--', content.file])
        : run('git', ['hash-object', '-w', '--stdin'], { input: content + '\n' })
      index('update-index', '--add', '--cacheinfo', '100644', blob, path)
    }
    index('rm', '-r', '-q', '--cached', '--ignore-unmatch', '--', candidateDir)
    if (candidate) index('read-tree', `--prefix=${candidateDir}/`, candidate)
    const next = commit(index('write-tree'), [parent], 'Nightdesk: checkpoint')
    const refs = [`${next}:${ref(stateBranch)}`]
    if (batch) refs.push(`${batch.head}:${ref(batch.branch)}`)
    git('push', '--atomic', 'origin', ...refs)
  } finally { rmSync(temp, { recursive: true, force: true }) }
}

// The finished work and its next goal reach the owner in one pull request.
function withGoal(parent, goal, blob = run('git', ['hash-object', '-w', '--stdin'], { input: goal + '\n' })) {
  const temp = mkdtempSync(join(tmpdir(), 'nightdesk-index-'))
  const index = (...args) => run('git', args, { env: { ...process.env, GIT_INDEX_FILE: join(temp, 'index') } })
  try {
    index('read-tree', parent)
    if (blob) index('update-index', '--add', '--cacheinfo', '100644', blob, 'GOAL.md')
    else index('rm', '-q', '--cached', '--ignore-unmatch', '--', 'GOAL.md')
    return commit(index('write-tree'), [parent], 'Set the next goal')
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
    // Keep the finished document, so the owner can read the result instead of its source.
    const built = join(cwd, 'main.pdf')
    let pdf
    if (passed && existsSync(built) && lstatSync(built).isFile() && lstatSync(built).size < 10e6) {
      pdf = join(mkdtempSync(join(tmpdir(), 'nightdesk-pdf-')), 'main.pdf')
      copyFileSync(built, pdf)
    }
    return { tree, passed, pdf, diagnostic: passed ? '' : clean((result.error?.message || '') + (result.stderr || result.stdout || '').slice(-2500)) }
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
  if (!exists(baseHead, 'GOAL.md')) return output({ phase: 'stopped', blocker: 'No goal. Add GOAL.md to continue.' })
  const written = show(baseHead, 'GOAL.md').trim(), writtenId = git('rev-parse', `${baseHead}:GOAL.md`)
  const config = load(baseHead, '.nightdesk/config.json')
  check(written && config.test?.trim() && config.owner, 'Missing owner goal, test command or owner')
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
  // A new commit on the goal branch always counts. Once taken up it stands until
  // GOAL.md changes on the default branch, which is then the newer wish.
  const { steer, branch: wanted } = action === 'begin' ? readGoal() : {}
  const newSteer = !!steer && s.steer?.id !== steer.id
  const goal = newSteer || (steer && s.steer.over === writtenId) ? steer.goal : written
  const target = action === 'begin' ? wanted || base : s.target ?? base
  const usable = target === base || (/^[A-Za-z0-9][\w.-]{0,60}$/.test(target) && !/\.\.|\.lock$|\.$/.test(target) && target !== goalBranch)
  let workHead = baseHead
  if (usable && target !== base && (action !== 'begin' || onRemote(target))) workHead = fetchHead(target)
  const files = {}
  if (s.idea) check(Number.isSafeInteger(s.idea.id) && sha(s.idea.base) && (!s.idea.head || sha(s.idea.head)), 'Unexpected idea')
  if (s.batch) check(/^claude\/nightdesk-batch-[a-f0-9]{8}$/.test(s.batch.branch) && sha(s.batch.head), 'Unexpected batch branch')
  if (s.project) check(/^[a-z][a-z0-9-]+$/.test(s.project), 'Unexpected subproject')
  const read = path => files[path] ?? (exists(branchHead, path) ? show(branchHead, path) : '')
  const append = (path, text) => { files[path] = `${read(path)}\n${text}`.trim() }
  const pkg = () => `ai-workspace-packages/ideas/${s.idea.id}`
  const packages = 'ai-workspace-packages'
  const lesson = (kind, text) => append(`ai-workspace-skills/${kind}.md`, `- ${stamp()}: ${field(text, 700)}`)
  const tip = () => s.batch?.head ?? workHead
  // Each failure shows that the idea was harder than it looked, so the next try gets one level more.
  function agentSettings() {
    if (s.phase === 'explore') return { explorer: { effort: 'medium' }, critic: { effort: 'medium' } }
    if (s.phase === 'plan') return { explorer: { model: 'sonnet', effort: 'low' } } // Only looks up sources.
    if (s.phase === 'assess') return { reviewer: { effort: 'high' }, explorer: { effort: 'medium' }, critic: { effort: 'medium' } }
    if (!s.idea || !['build', 'review'].includes(s.phase)) return
    const rated = Math.max(0, levels.indexOf(s.idea.difficulty ?? 'normal'))
    const { builder, ...judges } = effortFor[levels[Math.min(rated + s.idea.failures, levels.length - 1)]]
    return s.phase === 'build' ? { builder } : judges
  }
  const lessons = limit => ['ideas', 'building', 'testing'].map(k => tail(read(`ai-workspace-skills/${k}.md`), limit))
  const logFile = () => join(tmpdir(), `nightdesk-log-${basename(s.lease.id)}.txt`)
  // What the builder must fix: the latest review, without what was fine, and the output of the last failed test.
  function feedbackForBuilder() {
    let review = ''
    for (let n = s.idea.attempt; n > 0 && !review; n--) review = read(`${pkg()}/review-${n}.md`)
    return {
      'Latest review': review.split(/\n(?=- |By the )/).filter(x => !/^- (Met|Not checked):/.test(x)).join('\n'),
      'Output of the last failed test': existsSync(logFile()) ? readFileSync(logFile(), 'utf8') : '',
    }
  }
  // One file per agent, so the lead passes on a path instead of writing the same text again.
  function taskFiles({ files: folder, candidate, wholeBatch }) {
    const dir = mkdtempSync(join(tmpdir(), 'nightdesk-tasks-'))
    const put = (role, parts) => {
      const path = join(dir, `${role}.md`)
      writeFileSync(path, sheet(parts))
      return [`nightdesk-${role}`, path]
    }
    const goal = { Goal: s.goal, "Owner's topic": s.topic === s.goal ? '' : s.topic }
    const about = { ...goal, 'Project brief': read(`${packages}/PROJECT.md`) }
    const scouts = code => [
      put('explorer', { ...about, 'Project files': code, 'Searches in a row that found nothing': s.quiet ? String(s.quiet) : '',
        Lessons: lessons(3000).filter(Boolean), 'Past directions': tail(read(`${packages}/PAST-DIRECTIONS.md`), 5000),
        'Known paths': s.paths.map(p => [`${p.title} (${p.status}${p.slug ? `, new: ${p.slug}` : ''})`,
          ...(p.status === 'saved' ? [p.why, `First step: ${p.firstStep}`] : []), p.reason].filter(Boolean).join(' · ')) }),
      put('critic', { ...about, 'Project files': code, 'Known paths': s.paths.map(p => `${p.title} (${p.status})`) }),
    ]
    if (s.phase === 'explore') return scouts(folder)
    if (s.phase === 'build') return [put('builder', { ...about, 'Work folder': s.work, 'Project folder': s.project && `projects/${s.project}/`,
      Change: s.idea.title, Plan: s.idea.plan, 'Acceptance criteria': s.idea.criteria, ...feedbackForBuilder() })]
    // The judges get no brief: it can hold the lead's opinion of this change.
    if (s.phase === 'review') return ['reviewer', 'checker'].map(role => put(role, { ...goal, SHA: candidate.sha,
      'Code folder': role === 'checker' ? candidate.check : candidate.code, 'Diff file': candidate.diff, 'Acceptance criteria': s.idea.criteria }))
    if (s.phase === 'assess') return [
      ...(wholeBatch ? [put('reviewer', { Task: 'Whole-batch check', ...goal, SHA: wholeBatch.sha, 'Code folder': wholeBatch.code, 'Diff file': wholeBatch.diff,
        'New since the last whole-batch check': wholeBatch.recent, Ideas: s.batch.ideas.slice(-40).map(i => `${i.title} (${i.path}): ${i.summary ?? ''}`) })] : []),
      ...scouts(wholeBatch?.code ?? folder),
    ]
  }
  // The state file holds everything. The lead only sees what its next step needs; the rest it wrote itself or `begin` gave it.
  function report(extra) {
    const { phase, lease, direction, project, target, rounds, ideas, quiet, tests, review, blocker, retryAt, work, batch, idea, path } = s
    const start = action === 'begin'
    output({
      phase, lease: lease && { id: lease.id }, blocker: blocker || undefined, retryAt, direction, project: project || undefined, rounds, ideas, quiet, tests, review, work,
      ...(start ? { target, path } : {}),
      ...(start || action === 'finish' ? { goal: s.goal, topic: s.topic === s.goal ? undefined : s.topic } : {}),
      ...(lease && phase === 'explore' ? { paths: s.paths.map(({ title, status }) => ({ title, status })) } : {}),
      idea: idea && (start ? { title: idea.title, plan: idea.plan, criteria: idea.criteria, base: idea.base, attempt: idea.attempt, failures: idea.failures }
        : { title: idea.title, attempt: idea.attempt, failures: idea.failures }),
      batch: batch && { pr: batch.pr, concerns: batch.concerns, unresolved: batch.unresolved,
        ...(start ? { overview: batch.overview, ideas: batch.ideas.slice(-40).map(i => i.title) } : { count: batch.ideas.length }) },
      ...extra,
    })
  }
  function save(release = false, refs, extra) {
    s.updated = stamp()
    if (release) delete s.lease
    else s.lease.until = Date.now() + 35 * 60000
    // Once per start is enough: every saved copy stays in the branch's history.
    if (release && s.pdf && s.batch) {
      files[documentPath] = { file: s.pdf }
      s.batch.document = s.batch.ideas.length
    }
    if (release) delete s.pdf
    files[statePath] = json(s)
    checkpoint(branchHead, files, { ...refs, candidate: s.idea?.verdict === 'accept' ? undefined : s.idea?.tree })
    // The checkout may hold another task, or miss accepted work. Planning needs the real files.
    if (!release && (['explore', 'plan'].includes(s.phase) || (s.phase === 'assess' && !extra?.wholeBatch))) {
      const dir = join(mkdtempSync(join(tmpdir(), 'nightdesk-files-')), 'files')
      extract(tip(), dir)
      extra = { ...extra, files: dir }
    }
    const agents = release ? undefined : agentSettings()
    if (agents) extra = { ...extra, agents: Object.fromEntries(Object.entries(agents).map(([role, set]) => [`nightdesk-${role}`, set])) }
    const tasks = release ? undefined : taskFiles(extra ?? {})
    if (tasks) extra = { ...extra, tasks: Object.fromEntries(tasks) }
    report(extra)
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
    const release = s.wake >= ideasPerWake
    save(release, undefined, !release && s.phase === 'assess' ? batchFiles() : {})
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
    extract(s.idea.head, join(dir, 'check'))
    git('diff', '--no-ext-diff', `--output=${diff}`, s.idea.base, s.idea.head)
    return { candidate: { sha: s.idea.head, code, check: join(dir, 'check'), diff } }
  }
  // Everything the owner has not accepted yet, judged as one piece of work.
  function batchFiles() {
    if (!s.batch) return {}
    const dir = mkdtempSync(join(tmpdir(), 'nightdesk-batch-'))
    const code = join(dir, 'code'), diff = join(dir, 'change.diff')
    extract(s.batch.head, code)
    git('diff', '--no-ext-diff', `--output=${diff}`, git('merge-base', workHead, s.batch.head), s.batch.head)
    // An open batch keeps growing, and each check would otherwise read all of it again.
    let recent
    if (lstatSync(diff).size > longDiff && sha(s.batch.checked) && contains(s.batch.head, s.batch.checked)) {
      recent = join(dir, 'recent.diff')
      git('diff', '--no-ext-diff', `--output=${recent}`, s.batch.checked, s.batch.head)
    }
    return { wholeBatch: { sha: s.batch.head, code, diff, recent } }
  }
  function readFindings(list) {
    check(Array.isArray(list) && list.length <= 20, 'Provide at most 20 findings')
    return list.map(f => {
      check(typeof f.blocking === 'boolean', 'Each finding needs blocking true or false')
      return { file: field(f.file, 300), issue: field(f.issue, 600), blocking: f.blocking }
    })
  }
  function readVerdict(data, who) {
    check(data?.sha === s.idea.head, `The ${who}'s verdict is for a different commit`)
    check(['accept', 'revise'].includes(data.verdict), 'Verdict must be accept or revise')
    check(Array.isArray(data.criteria) && data.criteria.length === s.idea.criteria.length, 'Judge every acceptance criterion in order')
    const criteria = data.criteria.map(c => {
      check(typeof c.met === 'boolean', 'Each criterion needs met true or false')
      return { met: c.met, evidence: field(c.evidence, 600) }
    })
    const findings = readFindings(data.findings)
    // An empty list is a statement that everything was checked, so it must be there.
    check(Array.isArray(data.unchecked) && data.unchecked.length <= 5, 'List up to 5 things that were not checked, or an empty list')
    const problem = criteria.some(c => !c.met) || findings.some(f => f.blocking)
    check((data.verdict === 'revise') === problem, 'Verdict contradicts its criteria or findings')
    return { who, accepted: !problem, criteria, findings, unchecked: data.unchecked.map(u => field(u, 300)) }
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
    const b = s.batch, count = b.ideas.length, detailed = b.ideas.slice(-30), older = b.ideas.slice(0, -30)
    const list = (title, items) => items?.length ? `\n\n${title}\n${items.map(x => `- ${x}`).join('\n')}` : ''
    const content = {
      title: `Nightdesk: ${count} tested idea${count === 1 ? '' : 's'}`,
      body: [
        b.overview,
        s.nextGoal && `The earlier goal is finished. Merging this also accepts the next goal:\n\n${s.nextGoal.replace(/^/gm, '> ')}`,
        b.concerns?.length && `### Needs your attention${list('The check of the whole batch found:', b.concerns)}`,
        ...detailed.map(i => `### ${i.title}\n_${i.path}_\n\n${i.summary ?? i.plan?.slice(0, 500) ?? ''}` +
          (i.criteria ? `\n\n${i.criteria} of ${i.criteria} criteria met · ${i.attempts} attempt${i.attempts === 1 ? '' : 's'}` +
            (i.unchecked.length ? list('**Not checked**', i.unchecked) : '\n\nThe reviewers listed nothing as unchecked.') : '')),
        older.length && `### Earlier ideas in this batch${list('', older.slice(-200).map(i => i.title))}`,
        'Each idea passed your test command and was accepted by two separate Claude agents. They can share a mistake, so check what matters to you. Merge to accept everything, or comment and close to reject everything.',
      ].filter(Boolean).join('\n\n').slice(0, 60000),
    }
    const pr = matches[0] ?? api('/pulls', { ...content, head: s.batch.branch, base: target })
    check(pr.base.ref === target && !pr.auto_merge, 'PR target changed or auto-merge enabled')
    if (matches[0]?.state === 'open') api(`/pulls/${pr.number}`, content, 'PATCH')
    s.batch.pr = pr.number
    if (!s.pulls.some(p => p.number === pr.number)) s.pulls.push({ number: pr.number })
  }
  // An idea on an outdated base is rebuilt. Accepted work already moved the tip itself.
  function rebase() {
    if (!s.idea || s.idea.verdict === 'accept' || s.idea.base === tip()) return
    s.idea.base = tip()
    delete s.idea.head
    delete s.idea.tree
    if (s.phase === 'review') s.phase = 'build'
  }
  function newBatch() { s.batch ??= { branch: `claude/nightdesk-batch-${randomUUID().slice(0, 8)}`, ideas: [], since: stamp() } }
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
        delete s.dropped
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
    if (newSteer && s.phase === 'paused') s.phase = 'explore'
    if (Date.parse(s.retryAt) > Date.now()) return output({ phase: 'cooldown', retryAt: s.retryAt })
    delete s.retryAt
    if (s.phase === 'paused' || finishedPilot()) return report()
    if (git('rev-parse', '--is-shallow-repository') === 'true') git('fetch', '--quiet', '--no-tags', '--unshallow', 'origin')
    s.lease = { id: randomUUID(), until: 0 }
    s.blocker = ''
    s.wake = 0
    if (newSteer) s.steer = { id: steer.id, over: writtenId }
    // Cloud files disappear between sessions. Never reuse a persisted path.
    delete s.work
    delete s.pdf
    if (s.idea) delete s.idea.pdf
    feedback()
    const reset = () => {
      delete s.nextGoal
      Object.assign(s, { phase: 'explore', direction: 'Exploring', project: '', path: null, paths: [], drops: 0, lastAssessment: s.rounds })
      delete s.idea
      for (const name of ['PROJECT', 'DIRECTION', 'ASSESSMENT', 'PAST-DIRECTIONS']) files[`${packages}/${name}.md`] = ''
    }
    if (!usable) return pause(`BRANCH on the ${goalBranch} branch does not hold a usable branch name.`)
    if (target !== (s.target ?? base)) {
      // Another task. An open batch keeps its own pull request, and the owner decides on it there.
      if (target !== base && !onRemote(target)) {
        // It starts empty: the files on the default branch belong to another task.
        const tree = run('git', ['mktree'], { input: exists(baseHead, '.gitignore') ? git('ls-tree', baseHead, '--', '.gitignore') + '\n' : '' })
        workHead = commit(tree, [], `Start ${target}`)
        try { git('push', 'origin', `${workHead}:${ref(target)}`) } catch { return pause(`Could not create the branch ${target}. Create it on GitHub, then the loop continues.`) }
      }
      s.target = target
      s.batch = null
      delete s.dropped
      reset()
      goalRejected = false
    }
    const hash = text => createHash('sha256').update(text).digest('hex')
    if (goalRejected && !restarted && s.goalId === hash(goal)) { s.phase = 'paused'; return pause(turnedDown) }
    if (s.batch && fetchHead(s.batch.branch) !== s.batch.head) return pause('The batch branch changed outside the loop. Merge or close its PR.')
    let refs
    if (s.nextGoal && hash(s.nextGoal) === hash(goal)) delete s.nextGoal // The owner accepted it.
    else if (s.goalId && s.goalId !== hash(goal)) {
      // The owner's own goal always wins. Plans for an earlier one would mislead
      // the agents, but lessons still apply.
      if (s.nextGoal && s.batch) {
        s.batch.head = withGoal(s.batch.head, goal, exists(workHead, 'GOAL.md') ? git('rev-parse', `${workHead}:GOAL.md`) : null)
        refs = { batch: s.batch }
      }
      reset()
    }
    // The owner's own words, so that later goals chosen by the loop stay on the subject.
    if (!s.topic || !goal.includes(chosenByLoop)) s.topic = goal
    s.goalId = hash(goal)
    s.goal = s.nextGoal ?? goal
    if (s.batch) {
      if (!contains(s.batch.head, workHead)) {
        const merge = spawnSync('git', ['merge-tree', '--write-tree', s.batch.head, workHead], { encoding: 'utf8', timeout: 60000 })
        check(merge.status === 0 || merge.status === 1, 'Could not merge the default branch')
        if (merge.status === 1) return pause('The branch it builds on conflicts with the open batch. Merge or close its PR.')
        const result = testTree(merge.stdout.trim(), config.test)
        if (!result.passed) return pause('Tests fail after combining the open batch with the branch it builds on. Merge or close its PR.')
        s.batch.head = commit(result.tree, [s.batch.head, workHead], `Merge ${target}`)
        rebase()
        refs = { batch: s.batch }
      }
    }
    if (s.idea?.head && s.idea.verdict !== 'accept') {
      if (s.idea.tree) s.idea.head = commit(s.idea.tree, [s.idea.base], s.idea.title)
      else {
        // Saved by an older loop, which kept the commit itself. Build it again.
        delete s.idea.head
        if (s.phase === 'review') s.phase = 'build'
      }
    }
    if (s.phase === 'build' || (s.phase === 'assess' && s.afterAssessment === 'build')) prepareWorktree()
    // The rest is in the task files, and the direction is in `path`.
    const context = { brief: tail(read(`${packages}/PROJECT.md`), 4000), assessment: ['plan', 'assess'].includes(s.phase) ? tail(read(`${packages}/ASSESSMENT.md`), 2000) : undefined }
    save(false, refs, { testCommand: config.test, ...context, lessons: lessons(1500).filter(Boolean),
      ...(s.phase === 'context' ? { lastReview: read(`${pkg()}/review-${s.idea.attempt}.md`) || undefined } : {}),
      ...(s.phase === 'review' ? reviewFiles() : s.phase === 'assess' ? batchFiles() : {}) })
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
    if (!chosen) {
      s.quiet = (s.quiet ?? 0) + 1
      return pause('No path was worth pursuing this time. The next start looks more widely.')
    }
    delete s.quiet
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
    // An older schedule prompt sends no rating.
    const rating = data.difficulty ?? 'normal'
    check(levels.includes(rating), 'Difficulty must be easy, normal or hard')
    // Problems found in the whole batch come first. Reviewers judge each one like any other criterion.
    const repairs = s.batch?.unresolved ? [] : (s.batch?.concerns ?? [])
    s.idea = { id: ++s.serial, title: field(data.title, 100), plan: field(data.plan),
      criteria: [...data.criteria.map(c => field(c, 300)), ...repairs.map(c => `Fixed: ${c}`)],
      // A repair was missed by two reviewers once, so it is never easy.
      difficulty: repairs.length && rating === 'easy' ? 'normal' : rating,
      attempt: 0, failures: 0, base: tip(), ...(repairs.length ? { repairs: true } : {}) }
    files[`${pkg()}/plan.md`] = `${s.direction}\n${s.idea.title}\n${s.idea.plan}\n${s.idea.criteria.map(c => `- ${c}`).join('\n')}\nBase: ${s.idea.base}`
    s.phase = 'build'
    s.tests = 'Not run'; s.review = 'Not requested'
    rmSync(logFile(), { force: true })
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
      // Kept on this machine only: test output can hold private details.
      writeFileSync(logFile(), result.diagnostic)
      return save(false, undefined, { diagnostic: result.diagnostic.slice(-1000) })
    }
    rmSync(logFile(), { force: true })
    s.idea.tree = result.tree
    s.idea.head = commit(result.tree, [s.idea.base], s.idea.title)
    s.idea.pdf = result.pdf
    delete s.idea.verdict
    delete s.work
    s.phase = 'review'
    s.review = 'Waiting for both reviewers'
    return save(false, undefined, reviewFiles())
  }
  if (action === 'review') {
    check(s.phase === 'review', 'Nothing to review')
    const verdicts = [readVerdict(data.reviewer, 'reviewer'), readVerdict(data.checker, 'checker')]
    const accepted = verdicts.every(v => v.accepted)
    // The owner may have closed the batch during this wake.
    feedback()
    if (goalRejected) { s.phase = 'paused'; return pause(turnedDown) }
    if (s.phase !== 'review') { prepareWorktree(); return save() }
    s.rounds++
    s.idea.verdict = accepted ? 'accept' : 'revise'
    s.review = `${accepted ? 'Accepted' : 'Changes requested'} · ${s.idea.head}`
    files[`${pkg()}/review-${s.idea.attempt}.md`] = [s.review, ...verdicts.flatMap(v => [`By the ${v.who}: ${v.accepted ? 'accept' : 'revise'}`,
      ...v.criteria.map((c, i) => `- ${c.met ? 'Met' : 'Not met'}: ${s.idea.criteria[i]} (${c.evidence})`),
      ...v.findings.map(f => `- ${f.blocking ? 'Blocking' : 'Note'} ${f.file}: ${f.issue}`),
      ...v.unchecked.map(u => `- Not checked: ${u}`)])].join('\n')
    s.phase = 'context'
    if (!accepted) return save()
    newBatch()
    s.batch.head = s.idea.head
    s.batch.ideas.push({ title: s.idea.title, path: s.direction, criteria: s.idea.criteria.length, attempts: s.idea.attempt,
      unchecked: [...new Set(verdicts.flatMap(v => v.unchecked))], at: stamp() })
    if (s.idea.repairs) delete s.batch.concerns
    if (s.idea.pdf) s.pdf = s.idea.pdf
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
      const summary = field(data.summary, 600), overview = field(data.overview, 800)
      // The owner may have merged or closed the batch since the review.
      if (s.batch) {
        s.batch.ideas.at(-1).summary = summary
        s.batch.overview = overview
      }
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
      s.dropped = [...(s.dropped ?? []), { title: s.idea.title, path: s.direction, at: stamp() }].slice(-50)
      // Leave a repair that keeps failing to the owner instead of trying it forever.
      if (s.idea.repairs && s.batch) s.batch.unresolved = true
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
    let concerns = []
    if (s.batch) {
      check(data.batch?.sha === s.batch.head, 'Judge the whole batch at its current commit')
      concerns = readFindings(data.batch.findings).filter(f => f.blocking).slice(0, 4).map(f => `${f.file}: ${f.issue}`.slice(0, 600))
      check(!concerns.length || data.decision !== 'finished', 'Fix the problems in the batch before finishing')
    }
    files[`${packages}/ASSESSMENT.md`] = `${s.direction} · round ${s.rounds} · ${data.decision}\n${evidence}`
    // Checked before anything changes. Null means that nothing worthwhile is left.
    const next = data.decision === 'finished' && data.next !== null ? { goal: field(data.next?.goal, 1500), why: field(data.next?.why, 1500) } : null
    if (s.batch) {
      s.batch.checked = s.batch.head
      delete s.batch.unresolved
      if (concerns.length) s.batch.concerns = concerns
      else delete s.batch.concerns
    }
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
        s.goal = s.nextGoal = `${next.goal}\n\n${chosenByLoop} Why: ${next.why}`
        delete s.quiet
        newBatch()
        s.batch.head = withGoal(tip(), s.nextGoal)
      } else s.quiet = (s.quiet ?? 0) + 1
      s.phase = 'finish'
      return save(false, next ? { batch: s.batch } : undefined)
    }
    return advance()
  }
  if (action === 'finish') {
    check(s.phase === 'finish', 'The job is not finished')
    publishBatch()
    s.phase = 'explore'
    if (s.quiet) return pause('This goal is finished and no next one was good enough yet. The next start looks more widely.')
    return advance()
  }
  throw new Error('Unknown loop action')
}

try { main() } catch (error) {
  // Do not echo subprocess arguments, remote URLs, credentials or untrusted test logs.
  console.error(error.status != null ? 'Git or GitHub step failed. Check cloud access, branch state and concurrent runs.' : clean(error.message))
  process.exitCode = 1
}
