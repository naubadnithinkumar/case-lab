import React,{useState} from 'react';
import {ArrowLeft,CheckCircle2,Mail,ScanLine,Trash2} from 'lucide-react';
import {authMessage,displayNameOf,useAuth} from './AuthProvider';

type Mode='signin'|'signup'|'reset';

export function LoginPage({onBack}:{onBack:()=>void}){
 const auth=useAuth();
 const [mode,setMode]=useState<Mode>('signin');
 const [name,setName]=useState(''),[email,setEmail]=useState(''),[password,setPassword]=useState('');
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[info,setInfo]=useState('');

 async function submit(e:React.FormEvent){
  e.preventDefault();setError('');setInfo('');
  if(mode==='signup'&&password.length<8){setError('Choose a password of at least 8 characters.');return}
  setBusy(true);
  try{
   if(mode==='signin')await auth.signIn(email.trim(),password);
   else if(mode==='signup')await auth.signUp(name,email.trim(),password);
   else{await auth.resetPassword(email.trim());setInfo('If an account exists for that email, a reset link is on its way.')}
  }catch(err){setError(authMessage(err))}
  finally{setBusy(false)}
 }
 const title=mode==='signin'?'Sign in':mode==='signup'?'Create your account':'Reset password';

 return <main className="auth-page"><button className="back" onClick={onBack}><ArrowLeft size={16}/> Back</button>
  <section className="panel auth-card">
   <div className="auth-brand"><span className="brand-icon"><ScanLine size={22}/></span><div className="eyebrow">CASELAB ACCOUNT</div></div>
   <h1>{title}</h1>
   <p>{mode==='signup'?'Create cases, publish them, and generate crime scenes from a plot.':mode==='reset'?'Enter your email and we will send a reset link.':'Sign in to create and manage your cases. Playing published cases never requires an account.'}</p>
   {!auth.configured&&<p className="error">Sign-in is not configured for this deployment (missing Firebase settings).</p>}
   <form onSubmit={submit}>
    {mode==='signup'&&<label>Display name<input autoComplete="name" maxLength={60} value={name} onChange={e=>setName(e.target.value)} placeholder="Detective name"/></label>}
    <label>Email<input type="email" required autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)}/></label>
    {mode!=='reset'&&<label>Password<input type="password" required minLength={mode==='signup'?8:undefined} autoComplete={mode==='signup'?'new-password':'current-password'} value={password} onChange={e=>setPassword(e.target.value)}/></label>}
    {error&&<p className="error" role="alert">{error}</p>}
    {info&&<p className="auth-info" role="status"><CheckCircle2 size={16}/> {info}</p>}
    <button className="btn primary full" disabled={busy||!auth.configured}>{busy?'Please wait…':title}</button>
   </form>
   <div className="auth-links">
    {mode==='signin'&&<><button onClick={()=>{setMode('signup');setError('')}}>Create an account</button><button onClick={()=>{setMode('reset');setError('')}}>Forgot password?</button></>}
    {mode!=='signin'&&<button onClick={()=>{setMode('signin');setError('');setInfo('')}}>Back to sign in</button>}
   </div>
  </section></main>;
}

export function VerifyBanner({notify}:{notify:(s:string)=>void}){
 const auth=useAuth();
 const [busy,setBusy]=useState(false);
 if(!auth.user||auth.verified)return null;
 const run=async(fn:()=>Promise<unknown>,ok:string)=>{setBusy(true);try{const r=await fn();notify(r===false?'Email not verified yet.':ok)}catch(e){notify(authMessage(e))}finally{setBusy(false)}};
 return <div className="verify-banner" role="status"><Mail size={16}/><span>Verify <strong>{auth.user.email}</strong> to publish cases and use AI generation. You can keep editing drafts meanwhile.</span>
  <button disabled={busy} onClick={()=>run(auth.resendVerification,'Verification email sent')}>Resend email</button>
  <button disabled={busy} onClick={()=>run(auth.refreshVerification,'Email verified')}>I have verified</button></div>;
}

export function AccountPage({legacyCount,onImport,onSignedOut,notify}:{legacyCount:number;onImport:()=>void;onSignedOut:()=>void;notify:(s:string)=>void}){
 const auth=useAuth();
 const [name,setName]=useState(displayNameOf(auth.profile,auth.user));
 const [busy,setBusy]=useState(false),[error,setError]=useState('');
 if(!auth.user)return null;

 async function save(e:React.FormEvent){
  e.preventDefault();setBusy(true);setError('');
  try{await auth.renameAccount(name.trim());notify('Profile updated')}catch(err){setError(authMessage(err))}finally{setBusy(false)}
 }
 async function remove(){
  if(!confirm('Delete your account and all your cases? Published cases will be removed. This cannot be undone.'))return;
  setBusy(true);setError('');
  try{await auth.deleteAccount();onSignedOut();notify('Account deleted')}catch(err){setError(authMessage(err))}finally{setBusy(false)}
 }
 return <main className="list-page"><div className="section-heading"><div><div className="eyebrow">ACCOUNT</div><h1>Your profile</h1><p>{auth.user.email} · {auth.verified?'Email verified':'Email not verified'}</p></div>
  <button className="btn secondary" onClick={async()=>{await auth.signOut();onSignedOut()}}>Sign out</button></div>
  <div className="panel form-panel"><form onSubmit={save}><label>Display name<input maxLength={60} required value={name} onChange={e=>setName(e.target.value)}/></label>
   <button className="btn primary" disabled={busy||!name.trim()}>Save profile</button></form>
   {error&&<p className="error" role="alert">{error}</p>}
   {legacyCount>0&&!auth.profile?.localImportDone&&<><div className="line"/><h3>Cases saved in this browser</h3><p className="hint">{legacyCount} case(s) from the earlier local version can be moved to your account. They are imported as private drafts.</p><button className="btn secondary" onClick={onImport}>Import {legacyCount} case(s)</button></>}
   <div className="line"/><h3>Delete account</h3><p className="hint">Removes your profile, all your cases and AI drafts.</p>
   <button className="btn secondary danger-btn" disabled={busy} onClick={remove}><Trash2 size={16}/> Delete my account</button></div></main>;
}
