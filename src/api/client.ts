import type {Case} from '../scene-model';
import {llmHeaders} from '../ai/llmSettings';

export type Profile={uid:string;email:string;emailVerified:boolean;displayName:string;localImportDone:boolean};
export type Quota={limit:number;used:number;remaining:number;defaultModel?:string;defaultAvailable?:boolean};
export type PlanProp={key:string;asset_id:string;slot_id?:string|null;role:'clue'|'decoration';description:string;clue_title:string;clue_detail:string;time:string;requires_key?:string|null;points_to?:string|null};
export type PlanScene={scene_id:string;subtitle:string;narrative:string;props:PlanProp[]};
export type PlanSuspect={key:string;name:string;role:string;statement:string;motive?:string;alibi_clue_key?:string|null;statement_holds?:boolean};
export type DeductionStep={reasoning:string;clue_keys:string[];rules_out:string[]};
export type CasePlan={title:string;logline:string;adapted_plot:string;location:string;difficulty:string;duration:string;changes:{what:string;why:string}[];scenes:PlanScene[];suspects:PlanSuspect[];solution_suspect_key:string;solution_explanation:string;deduction_steps?:DeductionStep[];required_proof_keys:string[]};
export type Draft={id:string;status:string;prompt:string;plan:CasePlan;preview:Case;revisions:number;caseId?:string|null;expiresAt?:string|null;quota?:Quota};

export class ApiError extends Error{
 constructor(public status:number,message:string,public issues:string[]=[]){super(message)}
}

const BASE=(import.meta.env.VITE_API_URL||'').replace(/\/$/,'');
let tokenProvider:()=>Promise<string|null>=async()=>null;
export const setTokenProvider=(fn:()=>Promise<string|null>)=>{tokenProvider=fn};

function messageOf(detail:any):{message:string;issues:string[]}{
 if(typeof detail==='string')return {message:detail,issues:[]};
 if(detail&&typeof detail==='object'&&!Array.isArray(detail))return {message:String(detail.message||'Request failed'),issues:Array.isArray(detail.issues)?detail.issues:[]};
 if(Array.isArray(detail))return {message:detail.map(d=>d.msg).filter(Boolean).slice(0,3).join('; ')||'Request failed',issues:[]};
 return {message:'Request failed',issues:[]};
}

async function request<T>(path:string,method='GET',body?:unknown,auth=true):Promise<T>{
 const headers:Record<string,string>={};
 if(body!==undefined)headers['Content-Type']='application/json';
 if(auth){const token=await tokenProvider();if(token)headers.Authorization='Bearer '+token}
 if(path.startsWith('/ai/'))Object.assign(headers,llmHeaders());
 let res:Response;
 try{res=await fetch(BASE+'/api'+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body)})}
 catch{throw new ApiError(0,'Cannot reach the CaseLab server. Check your connection.')}
 if(res.status===204)return undefined as T;
 const data=await res.json().catch(()=>null);
 if(!res.ok){const {message,issues}=messageOf(data?.detail);throw new ApiError(res.status,message,issues)}
 return data as T;
}

// Fields owned by the server; never sent back as part of a case body.
const SERVER_FIELDS=['id','published','version','mine','system','ownerName','createdAt','updatedAt'] as const;
export function caseBody(c:Case){const body:any={...c};for(const k of SERVER_FIELDS)delete body[k];return body}

export const api={
 listPublished:()=>request<Case[]>('/cases/published'),
 listMine:()=>request<Case[]>('/cases/mine'),
 createCase:(c:Case)=>request<Case>('/cases','POST',caseBody(c)),
 updateCase:(c:Case,version:number)=>request<Case>('/cases/'+c.id,'PUT',{...caseBody(c),version}),
 deleteCase:(id:string)=>request<void>('/cases/'+id,'DELETE'),
 duplicateCase:(id:string)=>request<Case>('/cases/'+id+'/duplicate','POST'),
 publishCase:(id:string)=>request<Case>('/cases/'+id+'/publish','POST'),
 unpublishCase:(id:string)=>request<Case>('/cases/'+id+'/unpublish','POST'),
 importLocal:(cases:Case[])=>request<Case[]>('/cases/import-local','POST',{cases:cases.map(caseBody)}),
 me:()=>request<Profile>('/me'),
 updateMe:(displayName:string)=>request<Profile>('/me','PATCH',{displayName}),
 deleteMe:()=>request<void>('/me','DELETE'),
 quota:()=>request<Quota>('/ai/quota'),
 checkLlm:()=>request<{ok:boolean;model:string}>('/ai/llm-check','POST'),
 createDraft:(prompt:string,opts:{difficulty?:string;scene_count?:number}={})=>request<Draft>('/ai/case-drafts','POST',{prompt,...opts}),
 reviseDraft:(id:string,feedback:string)=>request<Draft>('/ai/case-drafts/'+id+'/revise','POST',{feedback}),
 approveDraft:(id:string)=>request<Case>('/ai/case-drafts/'+id+'/approve','POST'),
 rejectDraft:(id:string)=>request<void>('/ai/case-drafts/'+id,'DELETE')
};
