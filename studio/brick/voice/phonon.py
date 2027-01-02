#!/usr/bin/env python3
"""Phonon 31M (Gradium, Apache 2.0) on a plain CPU: converts the publisher's release bundle to ONNX once, then speaks.
setup:  phonon.py convert BUNDLE_DIR        say:  from phonon import Phonon; Phonon(dir).say("Hello.", "Toby", seed=1)  -> 24 kHz float array"""
import sys,os,json,numpy as np
def convert(d):
    import onnx;from onnx import helper as H,numpy_helper as NH,TensorProto as TP;from coremltools.proto import Model_pb2
    DT={10:np.float16,11:np.float32,23:np.int32,1:np.bool_}
    for pk,fns in(('flow-c1200',('step','prefill_32','prefill_64')),('mimi-c266',('step4','step2','step'))):
        base=f'{d}/{pk}.mlpackage/Data/com.apple.CoreML';s=Model_pb2.Model();s.ParseFromString(open(base+'/model.mlmodel','rb').read());blob=np.fromfile(base+'/weights/weight.bin',np.uint8)
        def val(v):
            t=v.type.tensorType;sh=[q.constant.size for q in t.dimensions]
            if v.WhichOneof('value')=='blobFileValue':
                o=v.blobFileValue.offset;m=blob[o:o+64].tobytes();assert m[:4]==b'\xef\xbe\xad\xde';n,p=np.frombuffer(m[8:24],np.uint64);return blob[int(p):int(p+n)].view(DT[t.dataType]).reshape(sh)
            q=v.immediateValue.tensor;k=q.WhichOneof('value')
            if k=='strings':return q.strings.values[0]
            a=np.frombuffer(q.bytes.values,DT[t.dataType]) if k=='bytes' else np.array(getattr(q,k).values,DT[t.dataType])
            return a.reshape(sh)
        desc={f.name:f for f in s.description.functions}
        for fn in fns:
            b=list(s.mlProgram.functions[fn].block_specializations.values())[0];C={};N=[];I={};n_=[0];shp={}
            for i in desc[fn].input:shp[i.name]=list(i.type.multiArrayType.shape)
            def cst(a):
                a=np.asarray(a);a=a.astype(np.float32) if a.dtype.kind=='f' else a.astype(np.int64);n_[0]+=1;nm=f'K{n_[0]}';I[nm]=NH.from_array(np.ascontiguousarray(a),nm);return nm
            def nd(t,i,o,**k):N.append(H.make_node(t,i,[o],**k))
            for o in b.operations:
                out=o.outputs[0].name if o.outputs else None
                if o.type=='const':C[out]=val(o.attributes['val']);continue
                shp[out]=[q.constant.size for q in o.outputs[0].type.tensorType.dimensions]
                A={}
                for k,a in o.inputs.items():
                    L=[(C[x.name] if x.name in C else x.name) if x.WhichOneof('binding')=='name' else val(x.value) for x in a.arguments];A[k]=L if k=='values' else L[0]
                T=lambda x:x if isinstance(x,str) else cst(x);x=A.get('x');ty=o.type
                if x is not None and not isinstance(x,str):q0=cst(x);shp[q0]=list(np.shape(x));x=q0
                if ty in('add','sub','mul'):nd(ty.capitalize(),[T(x),T(A['y'])],out)
                elif ty=='linear':nd('MatMul',[x,cst(A['weight'].T)],out+'_m');nd('Add',[out+'_m',cst(A['bias'])],out) if 'bias' in A else nd('Identity',[out+'_m'],out)
                elif ty=='matmul':
                    y=A['y'];q=[x,y]
                    for j,f in enumerate(('transpose_x','transpose_y')):
                        if bool(A.get(f,False)):nd('Transpose',[q[j]],f'{out}_t{j}',perm=[0,1,3,2]);q[j]=f'{out}_t{j}'
                    nd('MatMul',q,out)
                elif ty=='reshape':nd('Reshape',[x,cst(A['shape'])],out)
                elif ty=='transpose':nd('Transpose',[x],out,perm=[int(v) for v in A['perm']])
                elif ty=='concat':nd('Concat',[T(v) for v in A['values']],out,axis=int(A['axis']))
                elif ty=='softmax':nd('Softmax',[x],out,axis=int(A['axis']))
                elif ty=='gelu':nd('Gelu',[x],out,approximate='tanh' if 'TANH' in str(A['mode']) else 'none')
                elif ty=='silu':nd('Sigmoid',[x],out+'_s');nd('Mul',[x,out+'_s'],out)
                elif ty=='elu':nd('Elu',[x],out,alpha=float(A['alpha']))
                elif ty=='identity':nd('Identity',[x],out)
                elif ty=='reduce_sum':nd('ReduceSum',[x,cst(np.atleast_1d(A['axes']))],out,keepdims=int(bool(A['keep_dims'])))
                elif ty=='layer_norm':
                    ax=[int(v) for v in np.atleast_1d(A['axes'])];g=A.get('gamma');sz=shp[x][ax[0]];nd('LayerNormalization',[x,cst(np.ones(sz,'f') if g is None else g),cst(np.zeros(sz,'f') if A.get('beta') is None else A['beta'])],out,axis=ax[0],epsilon=float(A['epsilon']))
                elif ty=='slice_by_index':
                    r=len(shp[x]);bm=np.asarray(A.get('begin_mask',np.zeros(r,bool)));em=np.asarray(A.get('end_mask',np.zeros(r,bool)));B=np.where(bm,0,A['begin']);E_=np.where(em,2**40,np.asarray(A['end'],np.int64));assert 'squeeze_mask' not in A or not np.any(A['squeeze_mask'])
                    nd('Slice',[x,cst(B),cst(E_),cst(np.arange(r)),cst(np.asarray(A.get('stride',np.ones(r,int))))],out)
                elif ty=='conv':
                    p=[int(v) for v in A['pad']] if A['pad_type']=='custom' else [0,0];nd('Conv',[x,cst(A['weight'])]+([cst(A['bias'])] if 'bias' in A else []),out,strides=[int(v) for v in A['strides']],dilations=[int(v) for v in A['dilations']],group=int(A['groups']),pads=p)
                elif ty=='conv_transpose':
                    p=[int(v) for v in A['pad']] if A['pad_type']=='custom' else [0,0];nd('ConvTranspose',[x,cst(A['weight'])]+([cst(A['bias'])] if 'bias' in A else []),out,strides=[int(v) for v in A['strides']],dilations=[int(v) for v in A['dilations']],group=int(A['groups']),pads=p)
                else:raise SystemExit('unhandled '+ty)
            vi=lambda i:H.make_tensor_value_info(i.name,TP.FLOAT,list(i.type.multiArrayType.shape))
            m=H.make_model(H.make_graph(N,fn,[vi(i) for i in desc[fn].input],[vi(i) for i in desc[fn].output],list(I.values())),opset_imports=[H.make_opsetid('',20)]);m.ir_version=9;onnx.checker.check_model(m);onnx.save(m,f'{d}/{pk.split("-")[0]}-{fn}.onnx');print('wrote',pk,fn)
class Phonon:
    def __init__(s,d):
        import onnxruntime as rt;from safetensors.numpy import load_file
        s.d=d;s.cfg=json.load(open(d+'/bundle.json'));o=rt.SessionOptions();o.log_severity_level=3;o.intra_op_num_threads=int(__import__('os').environ.get('ORT_THREADS','0'));S=lambda n:rt.InferenceSession(f'{d}/{n}.onnx',o,providers=['CPUExecutionProvider']);s.step=S('flow-step');s.pre={32:S('flow-prefill_32'),64:S('flow-prefill_64')};s.mimi=S('mimi-step')
        w=load_file(d+'/host.safetensors');s.il=w['flow_lm.input_linear.weight'];s.bos=w['flow_lm.bos_emb'];s.cond=w['flow_lm.conditions'];s.emb=w['flow_lm.conditioner.embed.weight'];J=json.load(open(d+'/tokenizer.json'))['model'];s.voc={p:(i,c) for i,(p,c) in enumerate(J['vocab'])};s.unk=J.get('unk_id',0) or 0;s.big=max(map(len,s.voc));s.V={};s.load=load_file;s.mst=[(i.name,i.shape) for i in s.mimi.get_inputs()[4:]]
    def ids(s,text): # best-scoring split of every word into vocabulary pieces
        out=[]
        for w in text.split():
            w='\u2581'+w;B=[(0,None,None)]+[(-1e9,None,None)]*len(w)
            for e in range(1,len(w)+1):
                for a in range(max(0,e-s.big),e):
                    v=s.voc.get(w[a:e]);c=B[a][0]+(v[1] if v else -100-10*(e-a))
                    if (v or e-a==1) and c>B[e][0]:B[e]=(c,a,v[0] if v else s.unk)
            p=len(w);r=[]
            while p:r.append(B[p][2]);p=B[p][1]
            out+=r[::-1]
        assert s.unk not in out,'unknown character in: '+text
        return out
    @staticmethod
    def rope(p,t):a=(np.arange(p,p+t)[:,None]/10000**(np.arange(32)/32)).astype('f')[None,None];return np.cos(a),np.sin(a)
    def run(s,g,R,pos,emb,nv,noise=None):
        t=emb.shape[0];K,V,ok,n=R;m=np.full((t,1200+t),-1e4,'f');m[:,:1200][:,ok]=0;m[:,1200:][np.tril_indices(t)]=0;c,q=s.rope(pos,t);f=dict(emb=emb[None].astype('f'),cos=c,sin=q,mask=m[None,None],k_all_in=K,v_all_in=V)
        if noise is not None:f['noise']=noise
        o=dict(zip([x.name for x in g.get_outputs()],g.run(None,f)));K[:,:,n:n+t]=o['k_new'];V[:,:,n:n+t]=o['v_new'];ok[n:n+nv]=True;R[3]=n+t;return o
    def voice(s,name):
        if name not in s.V:
            e=s.load(f'{s.d}/voices/{name}.safetensors')['emb'][0];R=[np.zeros((6,8,1200,64),'f'),np.zeros((6,8,1200,64),'f'),np.zeros(1200,bool),0]
            for i in range(len(e)):s.run(s.step,R,i,e[i:i+1],1,np.zeros((1,32),'f'))
            s.V[name]=(R,len(e))
        R,n=s.V[name];return [R[0].copy(),R[1].copy(),R[2].copy(),R[3]],n
    def say(s,text,name='Toby',seed=0,temperature=None):
        text=' '.join(text.split());text=text[0].upper()+text[1:];text+='' if not text[-1].isalnum() else '.';after=3 if len(text.split())<=4 else 1;tk=s.ids(text);R,n=s.voice(name);P=32 if len(tk)<=32 else 64;assert len(tk)<=64,'sentence too long: split it'
        e=np.zeros((P,512),'f');e[:len(tk)]=s.emb[tk];s.run(s.pre[P],R,n,e,len(tk));rng=np.random.default_rng(seed);sd=np.sqrt(s.cfg['temperature'] if temperature is None else temperature);lat=s.bos;L=[];cd=None
        for i in range(400):
            o=s.run(s.step,R,n+len(tk)+i,(s.cond+s.il@lat)[None],1,rng.normal(0,sd,(1,32)).astype('f'));lat=o['next_latent'][0];L.append(lat)
            if o['eos'][0,0]>s.cfg['eos_threshold'] and cd is None:cd=after
            if cd is not None:
                if cd==0:break
                cd-=1
        st={k:np.zeros(sh,'f') for k,sh in s.mst};out=[]
        for i,l in enumerate(L):
            p=i*16;c,q=s.rope(p,16);m=np.full((16,266),-1e4,'f')
            for r in range(16):j=np.arange(r+1,250+r+1);m[r,j[p+j>=250]]=0
            o=dict(zip([x.name for x in s.mimi.get_outputs()],s.mimi.run(None,dict(latent=l[None,None],cos=c,sin=q,mask=m[None,None],**st))));out.append(o['pcm'].ravel());st={k:o[k+'_out'] for k in st}
        return np.concatenate(out)
if __name__=='__main__' and sys.argv[1]=='convert':convert(sys.argv[2])
