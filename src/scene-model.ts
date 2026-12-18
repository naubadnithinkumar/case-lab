export type ObjectType='laptop'|'phone'|'notebook'|'camera'|'document'|'photo'|'safe'|'key'|'audio'|'prop'|'exit';
export type Evidence={id:string;title:string;detail:string;category:string;time:string};
export type Behavior='clue'|'decoration'|'exit';
export type SceneObject={id:string;type:ObjectType;name:string;x:number;y:number;description:string;locked:boolean;password:string;evidence:Evidence;requires?:string;behavior?:Behavior;sprite?:string;width?:number;height?:number;rotation?:number;opacity?:number;flipX?:boolean;hidden?:boolean;editorLocked?:boolean;destination?:string};
export type Scene={id:string;name:string;subtitle:string;image:string;objects:SceneObject[];brightness?:number;tint?:'natural'|'cool'|'warm'|'noir';vignette?:number};
export type Case={id:string;title:string;description:string;location:string;difficulty:string;duration:string;scenes:Scene[];suspects:{id:string;name:string;role:string;statement:string}[];solution:string;answer:string;published:boolean;requiredProof?:string[]};
export type Asset={id:string;name:string;category:'Digital'|'Clues'|'Furniture'|'Navigation';type:ObjectType;behavior:Behavior;sprite?:string;width:number;height:number};
const prop=(id:string,name:string,category:Asset['category'],type:ObjectType,behavior:Behavior,width:number,height:number):Asset=>({id,name,category,type,behavior,sprite:'/assets/props/'+id+'.webp',width,height});
export const assets:Asset[]=[
 prop('laptop','Laptop','Digital','laptop','clue',23,25),
 prop('phone','Phone','Digital','phone','clue',10,15),
 prop('notebook','Notebook','Clues','notebook','clue',14,14),
 prop('safe','Lockbox','Clues','safe','clue',18,23),
 prop('folder','Document folder','Clues','document','clue',18,15),
 prop('lamp','Desk lamp','Furniture','prop','decoration',12,24),
 prop('desk','Writing desk','Furniture','prop','decoration',38,33),
 prop('chair','Chair','Furniture','prop','decoration',19,43),
 prop('cabinet','Filing cabinet','Furniture','prop','decoration',17,52),
 prop('plant','Potted plant','Furniture','prop','decoration',13,29),
 {id:'camera',name:'CCTV record',category:'Digital',type:'camera',behavior:'clue',width:12,height:13},
 {id:'audio',name:'Voice recording',category:'Digital',type:'audio',behavior:'clue',width:12,height:13},
 {id:'photo',name:'Photograph',category:'Clues',type:'photo',behavior:'clue',width:12,height:13},
 {id:'key',name:'Keycard',category:'Clues',type:'key',behavior:'clue',width:12,height:13},
 {id:'hotspot',name:'Evidence hotspot',category:'Clues',type:'document',behavior:'clue',width:14,height:13},
 {id:'exit',name:'Scene exit',category:'Navigation',type:'exit',behavior:'exit',width:14,height:14}
];
export const backgrounds=[{name:'Apartment study',src:'/assets/apartment.webp'},{name:'Records archive',src:'/assets/archive.webp'},{name:'Empty interrogation room',src:'/assets/empty-room.webp'},{name:'Blank canvas',src:''}];
export const behaviorOf=(o:SceneObject):Behavior=>o.behavior||'clue';
export const isClue=(o:SceneObject)=>behaviorOf(o)==='clue'&&!o.hidden;
export const allEvidence=(c:Case)=>c.scenes.flatMap(s=>s.objects.filter(isClue).map(o=>o.evidence));
export const clamp=(n:number,min:number,max:number)=>Math.max(min,Math.min(max,n));
export const uid=()=>Math.random().toString(36).slice(2,9);
export const transformOf=(o:SceneObject)=>({width:o.width??15,height:o.height??13,rotation:o.rotation??0,opacity:o.opacity??100});
export function makeObject(a:Asset,x:number,y:number):SceneObject {
 const id=uid();
 return {id,type:a.type,name:a.name,x,y,description:'Describe what the player sees.',locked:false,password:'',behavior:a.behavior,sprite:a.sprite,width:a.width,height:a.height,rotation:0,opacity:100,evidence:{id:'ev-'+id,title:a.name+' evidence',detail:'Add a clue or information the player can discover.',category:a.category,time:'19:00'}};
}
export function reorderLayers(objects:SceneObject[],id:string,move:'front'|'back'|'up'|'down'){
 const index=objects.findIndex(o=>o.id===id);if(index<0)return objects;const dest=move==='front'?objects.length-1:move==='back'?0:move==='up'?Math.min(objects.length-1,index+1):Math.max(0,index-1);
 if(dest===index)return objects;
 const next=objects.slice();const [o]=next.splice(index,1);next.splice(dest,0,o);return next;
}
export function cloneObject(o:SceneObject):SceneObject{
 const id=uid();return {...structuredClone(o),id,name:o.name+' copy',x:clamp(o.x+3,0,100),y:clamp(o.y+3,0,100),evidence:{...o.evidence,id:'ev-'+id},editorLocked:false};
}
export function caseIssues(c:Case):string[]{
 const issues:string[]=[];const ids=new Set(allEvidence(c).map(e=>e.id));const sceneIds=new Set(c.scenes.map(s=>s.id));
 if(!c.title.trim())issues.push('Give the case a title.');
 if(!c.scenes.length)issues.push('Add a location.');
 if(!ids.size)issues.push('Add at least one visible evidence clue.');
 if(!c.suspects.some(s=>s.id===c.solution))issues.push('Choose a responsible person in Solution.');
 for(const id of c.requiredProof||[])if(!ids.has(id))issues.push('A required solution clue is hidden, removed or no longer interactive.');
 const clues=c.scenes.flatMap(s=>s.objects.filter(isClue));
 for(const s of c.scenes)for(const o of s.objects.filter(o=>!o.hidden)){
  if(behaviorOf(o)==='exit'&&(!o.destination||!sceneIds.has(o.destination)||o.destination===s.id))issues.push(s.name+': '+o.name+' needs a different destination.');
  if(isClue(o)&&o.locked&&!o.password.trim())issues.push(s.name+': '+o.name+' needs a password.');
  if(isClue(o)&&o.requires&&!ids.has(o.requires))issues.push(s.name+': '+o.name+' requires an unavailable clue.');
  if(isClue(o)&&o.requires){
   const visited=new Set([o.evidence.id]);let next:string|undefined=o.requires;
   while(next){if(visited.has(next)){issues.push(s.name+': '+o.name+' has circular evidence requirements.');break}visited.add(next);next=clues.find(v=>v.evidence.id===next)?.requires;}
  }
 }
 return [...new Set(issues)];
}
export const lightingFilter=(s:Scene)=>'brightness('+(s.brightness??100)+'%) '+(s.tint==='noir'?'grayscale(1) contrast(1.15)':s.tint==='warm'?'sepia(.26) saturate(1.14)':s.tint==='cool'?'saturate(.75) hue-rotate(12deg)':'');
export const spriteTransform=(o:SceneObject)=>'translate(-50%, -50%) rotate('+(o.rotation??0)+'deg)';

export function starterFurniture():SceneObject[]{
 const placements=[{id:'cabinet',x:76,y:65,width:17,height:49},{id:'plant',x:16,y:78,width:13,height:25},{id:'desk',x:50,y:76,width:39,height:32},{id:'lamp',x:60,y:52,width:10,height:21},{id:'chair',x:31,y:82,width:17,height:37}];
 return placements.map(p=>({...makeObject(assets.find(a=>a.id===p.id)!,p.x,p.y),width:p.width,height:p.height}));
}
