// Builds the server-side catalog (scenes, slots, props) and sample cases from the
// TypeScript source of truth in src/. Run `npm run catalog:export` after editing
// scene-model.ts, sample-cases.ts or server/app/data/catalog-meta.json.
import {readFileSync} from 'node:fs';
import {assets,scenePresets} from '../src/scene-model.ts';
import {seed,other} from '../src/sample-cases.ts';

export const dataDir=new URL('../server/app/data/',import.meta.url);
const meta=JSON.parse(readFileSync(new URL('catalog-meta.json',dataDir),'utf8'));
const hiddenAssets=new Set(['exit','hotspot']);
const zone=(x,y)=>(y<62?'back':y<80?'middle':'front')+'-'+(x<34?'left':x>66?'right':'centre');

function baseSlots(sceneId){
 const preset=scenePresets.find(p=>p.id===sceneId);
 if(preset)return preset.placements.map(p=>[p.x,p.y]);
 const sample=[seed,...other].flatMap(c=>c.scenes).find(s=>s.id===sceneId);
 return sample?sample.objects.map(o=>[o.x,o.y]):[];
}

export function buildCatalog(){
 const scenes=Object.entries(meta.scenes).map(([id,m])=>{
  const preset=scenePresets.find(p=>p.id===id);
  const coords=[...(m.slots||baseSlots(id)),...(m.extraSlots||[])];
  const name=m.name||preset?.name,image=m.image||preset?.image;
  if(!name||!image)throw new Error('Scene needs a name and image: '+id);
  return {id,name,subtitle:m.subtitle||preset?.subtitle||'',image,mood:m.mood,tags:m.tags,slots:coords.map(([x,y],i)=>({id:'s'+(i+1),x,y,zone:zone(x,y)}))};
 });
 const props=assets.filter(a=>!hiddenAssets.has(a.id)).map(a=>{
  const m=meta.props[a.id];
  if(!m)throw new Error('Missing catalog-meta entry for prop '+a.id);
  const {id,name,category,type,behavior,sprite,width,height}=a;
  return {id,name,category,type,behavior,sprite:sprite||'',width,height,role:behavior==='clue'?'clue':'decoration',tags:m.tags,hint:m.hint};
 });
 for(const id of Object.keys(meta.props))if(!assets.some(a=>a.id===id))throw new Error('catalog-meta references unknown prop '+id);
 return {version:1,scenes,props};
}

export function buildSamples(){return [structuredClone(seed),...structuredClone(other)]}

export const outputs=()=>({'catalog.json':buildCatalog(),'sample-cases.json':buildSamples()});
export const serialize=v=>JSON.stringify(v,null,1)+'\n';
