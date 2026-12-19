import React,{createContext,useCallback,useContext,useEffect,useMemo,useState} from 'react';
import {FirebaseError} from 'firebase/app';
import {createUserWithEmailAndPassword,deleteUser,onIdTokenChanged,sendEmailVerification,sendPasswordResetEmail,signInWithEmailAndPassword,signOut as fbSignOut,updateProfile,User} from 'firebase/auth';
import {firebaseAuth,firebaseConfigured} from './firebase';
import {api,Profile,setTokenProvider} from '../api/client';

type AuthState={
 configured:boolean;ready:boolean;user:User|null;profile:Profile|null;verified:boolean;
 signUp:(name:string,email:string,password:string)=>Promise<void>;
 signIn:(email:string,password:string)=>Promise<void>;
 signOut:()=>Promise<void>;
 resetPassword:(email:string)=>Promise<void>;
 resendVerification:()=>Promise<void>;
 refreshVerification:()=>Promise<boolean>;
 renameAccount:(name:string)=>Promise<void>;
 deleteAccount:()=>Promise<void>;
 markImported:()=>void;
};
const Ctx=createContext<AuthState|null>(null);
export const useAuth=()=>{const v=useContext(Ctx);if(!v)throw new Error('useAuth outside AuthProvider');return v};

const MESSAGES:Record<string,string>={
 'auth/email-already-in-use':'An account with this email already exists. Try signing in.',
 'auth/invalid-email':'Enter a valid email address.',
 'auth/weak-password':'Choose a stronger password (at least 8 characters).',
 'auth/invalid-credential':'Incorrect email or password.',
 'auth/user-not-found':'Incorrect email or password.',
 'auth/wrong-password':'Incorrect email or password.',
 'auth/too-many-requests':'Too many attempts. Wait a few minutes and try again.',
 'auth/network-request-failed':'Network error. Check your connection and try again.',
 'auth/requires-recent-login':'For security, sign in again and then retry.'
};
export function authMessage(e:unknown){
 if(e instanceof FirebaseError)return MESSAGES[e.code]||'Something went wrong. Please try again.';
 return e instanceof Error?e.message:'Something went wrong. Please try again.';
}

export function AuthProvider({children}:{children:React.ReactNode}){
 const [user,setUser]=useState<User|null>(null);
 const [ready,setReady]=useState(!firebaseConfigured);
 const [profile,setProfile]=useState<Profile|null>(null);
 const [verified,setVerified]=useState(false);

 useEffect(()=>{
  setTokenProvider(async()=>firebaseAuth?.currentUser?firebaseAuth.currentUser.getIdToken():null);
  if(!firebaseAuth)return;
  return onIdTokenChanged(firebaseAuth,async u=>{
   setUser(u);setVerified(Boolean(u?.emailVerified));
   if(!u){setProfile(null);setReady(true);return}
   try{setProfile(await api.me())}catch{setProfile(null)}
   setReady(true);
  });
 },[]);

 const value=useMemo<AuthState>(()=>({
  configured:firebaseConfigured,ready,user,profile,verified,
  async signUp(name,email,password){
   const cred=await createUserWithEmailAndPassword(firebaseAuth!,email,password);
   if(name.trim())await updateProfile(cred.user,{displayName:name.trim()});
   await sendEmailVerification(cred.user).catch(()=>{});
   await cred.user.getIdToken(true);
   setProfile(await api.me().catch(()=>null));
  },
  async signIn(email,password){await signInWithEmailAndPassword(firebaseAuth!,email,password)},
  async signOut(){await fbSignOut(firebaseAuth!)},
  async resetPassword(email){await sendPasswordResetEmail(firebaseAuth!,email)},
  async resendVerification(){if(firebaseAuth?.currentUser)await sendEmailVerification(firebaseAuth.currentUser)},
  async refreshVerification(){
   const u=firebaseAuth?.currentUser;if(!u)return false;
   await u.reload();await u.getIdToken(true);
   setVerified(u.emailVerified);setProfile(await api.me().catch(()=>null));
   return u.emailVerified;
  },
  async renameAccount(name){setProfile(await api.updateMe(name));if(firebaseAuth?.currentUser)await updateProfile(firebaseAuth.currentUser,{displayName:name})},
  async deleteAccount(){
   const u=firebaseAuth?.currentUser;if(!u)return;
   await api.deleteMe();await deleteUser(u).catch(()=>fbSignOut(firebaseAuth!));
  },
  markImported(){setProfile(p=>p?{...p,localImportDone:true}:p)}
 }),[ready,user,profile,verified]);

 return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const displayNameOf=(profile:Profile|null,user:User|null)=>profile?.displayName||user?.displayName||user?.email?.split('@')[0]||'Detective';
