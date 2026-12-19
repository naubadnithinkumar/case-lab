import React,{useEffect,useState} from 'react';
import {ArrowLeft,Check,CheckCircle2,Lightbulb,RefreshCw,Sparkles,Trash2,Users,X} from 'lucide-react';
import {api,ApiError,Draft,Quota} from '../api/client';
import {Case} from '../scene-model';
import {PlayerScene} from '../SceneComposition';
import LlmSettingsPanel from './LlmSettingsPanel';
import {loadLlm} from './llmSettings';

type Props={verified:boolean;Icon:any;onBack:()=>void;onCreated:(c:Case)=>void;notify:(s:string)=>void};
const noop=()=>{};
const MAX_PROMPT=1500,MAX_REVISIONS=5;

export default function AiCaseCreator({verified,Icon,onBack,onCreated,notify}:Props){
 const [prompt,setPrompt]=useState(''),[difficulty,setDifficulty]=useState(''),[sceneCount,setSceneCount]=useState('');
 const [draft,setDraft]=useState<Draft|null>(null),[feedback,setFeedback]=useState('');
 const [quota,setQuota]=useState<Quota|null>(null),[busy,setBusy]=useState(''),[error,setError]=useState(''),[usingOwn,setUsingOwn]=useState(()=>!!loadLlm());

 useEffect(()=>{api.quota().then(setQuota).catch(()=>{})},[]);

 async function run(label:string,fn:()=>Promise<void>){
  setBusy(label);setError('');
  try{await fn()}catch(e){setError(e instanceof ApiError?e.message:'Something went wrong. Please try again.')}
  finally{setBusy('')}
 }
 const generate=()=>run('Designing your crime scene…',async()=>{
  const d=await api.createDraft(prompt.trim(),{difficulty:difficulty||undefined,scene_count:sceneCount?Number(sceneCount):undefined});
  setDraft(d);if(d.quota)setQuota(d.quota);
 });
 const revise=()=>draft&&run('Revising the plan…',async()=>{
  const d=await api.reviseDraft(draft.id,feedback.trim());setDraft(d);setFeedback('');
 });
 const approve=()=>draft&&run('Building your case…',async()=>{
  const created=await api.approveDraft(draft.id);notify('Case created as a private draft');onCreated(created);
 });
 async function discard(backToPrompt:boolean){
  if(draft)await api.rejectDraft(draft.id).catch(()=>{});
  setDraft(null);setFeedback('');setError('');
  if(!backToPrompt)onBack();
 }

 const tooShort=prompt.trim().length<20;
 const blocked=!verified||(!usingOwn&&quota!==null&&(quota.remaining<=0||quota.defaultAvailable===false));

 if(!draft)return <main className="list-page ai-page">
  <button className="back" onClick={onBack}><ArrowLeft size={16}/> Case Studio</button>
  <div className="section-heading"><div><div className="eyebrow"><Sparkles size={13}/> AI CASE CREATOR</div><h1>Describe your crime scene</h1><p>Write the plot in your own words. The AI adapts it to the locations and props CaseLab has, then you review and approve before anything is created.</p></div></div>
  <div className="panel form-panel">
   <label>Your plot<textarea rows={7} maxLength={MAX_PROMPT} value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder="e.g. A museum curator is found dead after hours. A forged ledger, a missing key and a muddy footprint point to someone on the night staff…"/></label>
   <div className="row"><span className="hint">{prompt.length}/{MAX_PROMPT} characters</span>
    <label>Difficulty<select value={difficulty} onChange={e=>setDifficulty(e.target.value)}><option value="">AI decides</option>{['Easy','Moderate','Hard'].map(v=><option key={v}>{v}</option>)}</select></label>
    <label>Locations<select value={sceneCount} onChange={e=>setSceneCount(e.target.value)}><option value="">AI decides</option>{[1,2,3,4].map(v=><option key={v}>{v}</option>)}</select></label></div>
   {!verified&&<p className="error">Verify your email address to use AI generation.</p>}
   {quota&&(usingOwn?<p className="hint">Using your own OpenAI key. No daily limit.</p>:<p className="hint">{quota.remaining} of {quota.limit} generations left today.</p>)}
   {error&&<p className="error" role="alert">{error}</p>}
   <button className="btn primary" disabled={tooShort||blocked||!!busy} onClick={generate}><Sparkles size={16}/> {busy||'Generate crime scene plan'}</button>
   {tooShort&&prompt.length>0&&<p className="hint">Add a little more detail (at least 20 characters).</p>}
  </div>
  <LlmSettingsPanel quota={quota} usingOwn={usingOwn} onChange={setUsingOwn}/></main>;

 const {plan,preview}=draft;
 const clueTitle=(key:string)=>plan.scenes.flatMap(s=>s.props).find(p=>p.key===key)?.clue_title||key;
 const suspectName=(key:string)=>plan.suspects.find(s=>s.key===key)?.name||key;
 const steps=plan.deduction_steps||[];
 const revisionsLeft=MAX_REVISIONS-draft.revisions;
 return <main className="list-page ai-page">
  <button className="back" onClick={()=>discard(true)}><ArrowLeft size={16}/> Edit prompt</button>
  <div className="section-heading"><div><div className="eyebrow"><Sparkles size={13}/> REVIEW &amp; APPROVE</div><h1>{plan.title}</h1><p>{plan.logline}</p></div>
   <div className="ai-actions"><button className="btn quiet" disabled={!!busy} onClick={()=>discard(false)}><Trash2 size={16}/> Discard</button>
    <button className="btn primary" disabled={!!busy||!verified} onClick={approve}><Check size={16}/> {busy==='Building your case…'?busy:'Approve & create case'}</button></div></div>
  {error&&<p className="error" role="alert">{error}</p>}
  <p className="hint">Nothing has been saved yet. Approving creates a private draft case that you can still edit in the Studio before publishing.</p>

  <section className="panel ai-compare"><div><div className="eyebrow">YOUR PLOT</div><p>{draft.prompt}</p></div><div><div className="eyebrow accent">ADAPTED PLOT</div><p>{plan.adapted_plot}</p></div></section>

  {plan.changes.length>0&&<section className="panel"><h3><Lightbulb size={17}/> What the AI changed to fit CaseLab</h3><ul className="ai-changes">{plan.changes.map((c,i)=><li key={i}><strong>{c.what}</strong>{c.why&&<span> — {c.why}</span>}</li>)}</ul></section>}

  <h2 className="ai-h">Locations &amp; props</h2>
  <div className="ai-scenes">{plan.scenes.map((s,i)=>{const sc=preview.scenes[i];return <article className="panel ai-scene" key={s.scene_id+i}>
   <div className="eyebrow">LOCATION {String(i+1).padStart(2,'0')}</div><h3>{sc?.name||s.scene_id}</h3>{s.narrative&&<p>{s.narrative}</p>}
   {sc&&<div className="ai-preview" aria-hidden="true"><PlayerScene scene={sc} collected={[]} onOpen={noop} onNavigate={noop} Icon={Icon} showMarkers={true}/></div>}
   <ul className="ai-props">{s.props.map((p,j)=><li key={p.key}><span className={'tag-pill '+p.role}>{p.role==='clue'?'Clue':'Decor'}</span> {p.role==='clue'&&p.points_to&&<span className={'tag-pill '+(p.points_to===plan.solution_suspect_key?'clue':'herring')}>{p.points_to===plan.solution_suspect_key?'Points to culprit':'Red herring → '+suspectName(p.points_to)}</span>} <strong>{sc?.objects[j]?.name||p.asset_id}</strong>{p.role==='clue'&&<> — {p.clue_title}: {p.clue_detail}</>}{p.role!=='clue'&&<> — {p.description}</>}</li>)}</ul></article>})}</div>

  <h2 className="ai-h"><Users size={20}/> Suspects</h2>
  <div className="ai-suspects">{plan.suspects.map(s=><article className={'panel '+(s.key===plan.solution_suspect_key?'ai-culprit':'')} key={s.key}><h3>{s.name}{s.key===plan.solution_suspect_key&&<span className="tag-pill clue">Culprit</span>}</h3><div className="muted small">{s.role}</div>{s.motive&&<p className="suspect-motive"><strong>Motive:</strong> {s.motive}</p>}<blockquote>{s.statement}</blockquote>{s.alibi_clue_key&&<div className="ai-meta"><span className={'tag-pill '+(s.statement_holds===false?'herring':'clue')}>{s.statement_holds===false?'Statement contradicted by':'Statement confirmed by'}: {clueTitle(s.alibi_clue_key)}</span></div>}</article>)}</div>

  <section className="panel"><h3><CheckCircle2 size={17}/> Solution</h3><p>{plan.solution_explanation}</p>{steps.length>0&&<ol className="ai-steps">{steps.map((st,i)=><li key={i}>{st.reasoning}<small>Evidence: {st.clue_keys.map(clueTitle).join(', ')}{st.rules_out.length>0&&' · Rules out: '+st.rules_out.map(suspectName).join(', ')}</small></li>)}</ol>}<div className="hint">Players must cite: {plan.required_proof_keys.map(clueTitle).join(' · ')}</div></section>

  <section className="panel ai-revise"><h3><RefreshCw size={17}/> Not quite right?</h3>
   <label>Tell the AI what to change<textarea rows={3} maxLength={600} value={feedback} onChange={e=>setFeedback(e.target.value)} placeholder="e.g. Make the caretaker the culprit and add a second location outdoors."/></label>
   <button className="btn secondary" disabled={!!busy||feedback.trim().length<5||revisionsLeft<=0||(!usingOwn&&quota!==null&&quota.remaining<=0)} onClick={revise}><RefreshCw size={16}/> {busy==='Revising the plan…'?busy:'Regenerate with feedback'}</button>
   <span className="hint"> {revisionsLeft>0?revisionsLeft+' revision(s) left':'Revision limit reached. Approve this plan or edit your prompt.'}{quota&&!usingOwn?` · ${quota.remaining} generation(s) left today`:''}{usingOwn?' · using your own key':''}</span></section>
 </main>;
}
