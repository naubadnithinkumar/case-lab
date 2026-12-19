export type ObjectType='laptop'|'phone'|'notebook'|'camera'|'document'|'photo'|'safe'|'key'|'audio'|'prop'|'exit';
export type Evidence={id:string;title:string;detail:string;category:string;time:string};
export type Behavior='clue'|'decoration'|'exit';
export type SceneObject={id:string;type:ObjectType;name:string;x:number;y:number;description:string;locked:boolean;password:string;evidence:Evidence;requires?:string;behavior?:Behavior;sprite?:string;width?:number;height?:number;rotation?:number;opacity?:number;flipX?:boolean;hidden?:boolean;editorLocked?:boolean;destination?:string};
export type Scene={id:string;name:string;subtitle:string;image:string;objects:SceneObject[];brightness?:number;tint?:'natural'|'cool'|'warm'|'noir';vignette?:number};
export type Case={id:string;title:string;description:string;location:string;difficulty:string;duration:string;scenes:Scene[];suspects:{id:string;name:string;role:string;statement:string;motive?:string}[];solution:string;answer:string;published:boolean;requiredProof?:string[];redHerrings?:string[];version?:number;mine?:boolean;system?:boolean;ownerName?:string};
export type Asset={id:string;name:string;category:'Digital'|'Clues'|'Furniture'|'Navigation';type:ObjectType;behavior:Behavior;sprite?:string;width:number;height:number};
const prop=(id:string,name:string,category:Asset['category'],type:ObjectType,behavior:Behavior,width:number,height:number,format='webp'):Asset=>({id,name,category,type,behavior,sprite:'/assets/props/'+id+'.'+format,width,height});
// Scene dimensions are percentages of a 16:9 canvas, not square pixels.
// Keep each new cutout's pixel aspect ratio instead of stretching it to fit.
const renderedProp=(id:string,name:string,width:number,pixelWidth:number,pixelHeight:number,type:ObjectType='prop',category:Asset['category']='Clues',behavior:Behavior='clue',format='webp'):Asset=>prop(id,name,category,type,behavior,width,Math.round(width*16/9*pixelHeight/pixelWidth*10)/10,format);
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
 renderedProp('key-ring','Key ring',10,562,357,'key'),
 renderedProp('wallet','Wallet',10,568,360),
 renderedProp('wristwatch','Wristwatch',8,569,567),
 renderedProp('broken-spectacles','Broken spectacles',12,569,391),
 renderedProp('sunglasses','Sunglasses',12,568,331),
 renderedProp('handbag','Handbag',15,464,569),
 renderedProp('briefcase','Leather briefcase',19,568,391),
 renderedProp('id-badge','Visitor ID badge',8,569,466,'key'),
 renderedProp('glove','Single glove',10,568,477),
 renderedProp('baseball-cap','Baseball cap',12,800,533,'prop','Clues','clue','png'),
 renderedProp('coffee-mug','Stained coffee mug',7,546,568),
 renderedProp('drinking-glass','Drinking glass',6,384,569),
 renderedProp('water-bottle','Water bottle',6,252,568),
 renderedProp('bottle-cap','Bottle cap',3,568,458),
 renderedProp('thermos','Thermos',6,260,569),
 renderedProp('flashlight','Flashlight',12,568,337),
 renderedProp('umbrella','Folded umbrella',22,800,533,'prop','Furniture','decoration','png'),
 renderedProp('tissue-box','Tissue box',12,568,476,'prop','Furniture','decoration'),
 renderedProp('crumpled-note','Crumpled note',10,568,353,'document'),
 renderedProp('open-envelope','Open envelope and letter',12,562,361,'document'),
 renderedProp('newspaper','Newspaper',19,568,331,'document'),
 renderedProp('receipt','Store receipt',7,568,456,'document'),
 renderedProp('scattered-papers','Scattered papers',18,568,329,'document'),
 renderedProp('torn-photograph','Torn photograph',10,568,329,'photo'),
 renderedProp('pen','Pen',9,568,232),
 renderedProp('usb-drive','USB drive',6,568,292,'prop','Digital'),
 renderedProp('handgun','Handgun (inert prop)',12,800,533,'prop','Clues','clue','png'),
 renderedProp('spent-casing','Spent cartridge casing',3,569,361),
 renderedProp('broken-glass','Broken glass cluster',14,568,357),
 renderedProp('mud-trail','Mud trail',22,569,340),
 renderedProp('overturned-wastebasket','Overturned wastebasket',18,568,363,'prop','Furniture','decoration'),
 renderedProp('evidence-marker','Evidence marker 7',7,568,544,'prop','Clues','decoration'),
 renderedProp('evidence-bag','Labeled evidence bag',12,568,396),
 renderedProp('fingerprint-brush','Fingerprint brush',11,568,271,'prop','Clues','decoration'),
 renderedProp('measuring-ruler','Measuring ruler',12,568,249,'prop','Clues','decoration'),
 renderedProp('cassette-recorder','Cassette recorder',13,800,800,'audio','Digital','clue','png'),
 renderedProp('access-lanyard','Access-card lanyard',11,800,800,'key','Clues','clue','png'),
 renderedProp('motel-key','Motel key',8,800,800,'key','Clues','clue','png'),
 renderedProp('film-camera','35mm film camera',12,800,800,'photo','Clues','clue','png'),
 renderedProp('transit-map','Folded transit map',13,800,800,'document','Clues','clue','png'),
 renderedProp('film-canister','Film canister',6,800,800,'photo','Clues','clue','png'),
 renderedProp('padlock-chain','Padlock and chain',11,800,800,'prop','Clues','clue','png'),
 renderedProp('evidence-tape','Evidence tape roll',11,800,800,'prop','Clues','decoration','png'),
 renderedProp('knife','Stained knife',13,800,400,'prop','Clues','clue','png'),
 renderedProp('blood-smear','Dried blood smear',16,800,266,'prop','Clues','clue','png'),
 renderedProp('torn-fabric','Torn sleeve fabric',12,800,533,'prop','Clues','clue','png'),
 renderedProp('frayed-rope','Frayed rope',15,800,533,'prop','Clues','clue','png'),
 renderedProp('crowbar','Worn crowbar',15,800,533,'prop','Clues','clue','png'),
 renderedProp('stained-cloth','Stained cloth',12,800,533,'prop','Clues','clue','png'),
 {id:'camera',name:'CCTV record',category:'Digital',type:'camera',behavior:'clue',width:12,height:13},
 {id:'audio',name:'Voice recording',category:'Digital',type:'audio',behavior:'clue',width:12,height:13},
 {id:'photo',name:'Photograph',category:'Clues',type:'photo',behavior:'clue',width:12,height:13},
 {id:'key',name:'Keycard',category:'Clues',type:'key',behavior:'clue',width:12,height:13},
 {id:'hotspot',name:'Evidence hotspot',category:'Clues',type:'document',behavior:'clue',width:14,height:13},
 {id:'exit',name:'Scene exit',category:'Navigation',type:'exit',behavior:'exit',width:14,height:14}
];
export const backgrounds=[
 {name:'Apartment study',src:'/assets/apartment.webp'},
 {name:'Records archive',src:'/assets/archive.webp'},
 {name:'Empty interrogation room',src:'/assets/empty-room.webp'},
 {name:'Radio control room',src:'/assets/radio-control-room.jpg'},
 {name:'Parking garage',src:'/assets/parking-garage.jpg'},
 {name:'Hotel service corridor',src:'/assets/hotel-service-corridor.jpg'},
 {name:'Executive office',src:'/assets/executive-office.jpg'},
 {name:'Old temple',src:'/assets/old-temple.jpg'},
 {name:'Roadside shop',src:'/assets/roadside-shop.jpg'},
 {name:'IT workspace',src:'/assets/it-workspace.jpg'},
 {name:'Harbour',src:'/assets/harbour.jpg'},
 {name:'Old well',src:'/assets/old-well.jpg'},
 {name:'Forest path',src:'/assets/forest.jpg'},
 {name:'House backyard',src:'/assets/house-backyard.jpg'},
 {name:'Blank canvas',src:''}
];
export const behaviorOf=(o:SceneObject):Behavior=>o.behavior||'clue';
export const isClue=(o:SceneObject)=>behaviorOf(o)==='clue'&&!o.hidden;
export const allEvidence=(c:Case)=>c.scenes.flatMap(s=>s.objects.filter(isClue).map(o=>o.evidence));
// Outcome of the player's final report. 'misleading' = right suspect and enough proof, but a red-herring clue was cited.
export function deductionOutcome(c:Case,suspectId:string,proof:string[]):'correct'|'wrong'|'misleading'{
 const available=new Set(allEvidence(c).map(e=>e.id));
 const required=(c.requiredProof||[]).filter(id=>available.has(id));
 const supported=required.length?required.every(id=>proof.includes(id)):proof.length>=Math.min(2,available.size);
 if(suspectId!==c.solution||!supported)return 'wrong';
 return (c.redHerrings||[]).some(id=>proof.includes(id))?'misleading':'correct';
}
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
// Older saved scenes store sprite URLs and dimensions directly on each object.
// Update replaced artwork while retaining each creator's size adjustment.
export function upgradeReplacedProps(cases:Case[]):Case[]{
 const oldHeights:Record<string,number>={'baseball-cap':Math.round(12*16/9*526/569*10)/10,handgun:Math.round(12*16/9*329/569*10)/10,umbrella:Math.round(22*16/9*214/569*10)/10};
 return cases.map(c=>({...c,scenes:c.scenes.map(s=>({...s,objects:s.objects.map(o=>{
  const id=o.sprite?.match(/^\/assets\/props\/(baseball-cap|handgun|umbrella)\.webp$/)?.[1];
  if(!id)return o;
  const asset=assets.find(a=>a.id===id)!;
  return {...o,sprite:asset.sprite,height:Math.round((o.height??oldHeights[id])*asset.height/oldHeights[id]*10)/10};
 })}))}));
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

type PresetPlacement={assetId:string;x:number;y:number;description?:string;title?:string;detail?:string;time?:string};
export type ScenePreset={id:string;name:string;subtitle:string;image:string;placements:PresetPlacement[]};
export const scenePresets:ScenePreset[]=[
 {id:'radio-control-room',name:'Radio control room',subtitle:'An after-hours broadcast desk',image:'/assets/radio-control-room.jpg',placements:[
  {assetId:'cassette-recorder',x:54,y:52,description:'A portable recorder sits beside the station equipment.',title:'Late-night recording',detail:'A short segment was recorded after the scheduled sign-off.',time:'22:17'},
  {assetId:'film-canister',x:58,y:48,description:'A sealed roll of film sits among the recording cases.',title:'Unprocessed film',detail:'The roll was set aside for later development.',time:'22:20'},
  {assetId:'access-lanyard',x:74,y:78,description:'A visitor lanyard was dropped near the desk.',title:'After-hours visitor badge',detail:'The badge belongs to someone who entered after the station closed.',time:'22:26'}
 ]},
 {id:'parking-garage',name:'Underground garage',subtitle:'The lower level after midnight',image:'/assets/parking-garage.jpg',placements:[
  {assetId:'transit-map',x:55,y:75,description:'A folded map lies near the drain.',title:'Marked route',detail:'One route ends beside the building service entrance.',time:'23:08'},
  {assetId:'padlock-chain',x:71,y:79,description:'A heavy padlock and chain were left on the concrete.',title:'Damaged lock',detail:'Fresh abrasions suggest the lock was removed recently.',time:'23:10'},
  {assetId:'evidence-tape',x:83,y:87}
 ]},
 {id:'hotel-service-corridor',name:'Hotel service corridor',subtitle:'A quiet passage behind the guest rooms',image:'/assets/hotel-service-corridor.jpg',placements:[
  {assetId:'motel-key',x:32,y:64,description:'A worn room key rests on the service table.',title:'Room key',detail:'The key connects this corridor to an off-site lodging room.',time:'00:12'},
  {assetId:'film-camera',x:22,y:68,description:'A compact film camera was left beside the linens.',title:'Nearly spent film roll',detail:'The camera counter shows that only a few frames remain.',time:'00:15'}
 ]},
 {id:'executive-office',name:'Executive office',subtitle:'A private workspace after closing',image:'/assets/executive-office.jpg',placements:[
  {assetId:'folder',x:47,y:54,description:'A document folder sits near the edge of the desk.',title:'Draft transfer order',detail:'The file contains an unsigned transfer order dated after office hours.',time:'20:35'},
  {assetId:'cassette-recorder',x:22,y:55,description:'A portable recorder sits on the desk, away from the office equipment.',title:'Private voice memo',detail:'A brief memo mentions a meeting after the building closes.',time:'20:41'},
  {assetId:'access-lanyard',x:84,y:80,description:'A visitor lanyard was dropped near the glass partition.',title:'Visitor credential',detail:'The badge was left behind after an evening visit to the office.',time:'20:49'}
 ]},
 {id:'old-temple',name:'Old temple',subtitle:'Rain-dark stone after closing',image:'/assets/old-temple.jpg',placements:[
  {assetId:'torn-fabric',x:41,y:81,description:'A torn piece of dark sleeve fabric is caught beside the steps.',title:'Torn sleeve',detail:'The weave matches clothing seen in an earlier photograph.',time:'21:06'},
  {assetId:'blood-smear',x:71,y:84,description:'A narrow dried stain crosses the wet stone.',title:'Stain on the courtyard',detail:'The stain continues toward the side passage.',time:'21:09'},
  {assetId:'knife',x:58,y:72,description:'A worn knife lies below the temple steps.',title:'Knife by the steps',detail:'Its blade carries a small, dark stain near the tip.',time:'21:12'}
 ]},
 {id:'roadside-shop',name:'Roadside shop',subtitle:'A corner shop beside the evening traffic',image:'/assets/roadside-shop.jpg',placements:[
  {assetId:'receipt',x:28,y:64,description:'A damp receipt sits on the shop counter.',title:'Late purchase receipt',detail:'The purchase time is later than the shopkeeper recalled.',time:'20:42'},
  {assetId:'baseball-cap',x:69,y:79,description:'A worn cap was left on the pavement by the entrance.',title:'Cap at the shop',detail:'Rain has darkened the fabric, but the inside label remains legible.',time:'20:47'},
  {assetId:'blood-smear',x:83,y:89,description:'A faint dried smear remains near the curb.',title:'Curbside stain',detail:'The mark runs along the direction of the departing traffic.',time:'20:50'}
 ]},
 {id:'it-workspace',name:'IT workspace',subtitle:'An empty office after the night shift',image:'/assets/it-workspace.jpg',placements:[
  {assetId:'access-lanyard',x:29,y:73,description:'An access badge lies on the nearest desk.',title:'Night-shift credential',detail:'The badge was used after its owner had signed out.',time:'23:14'},
  {assetId:'usb-drive',x:49,y:68,description:'A USB drive sits beside the keyboard.',title:'Unlabeled USB drive',detail:'The drive contains a copy of a recently deleted log.',time:'23:18'},
  {assetId:'stained-cloth',x:72,y:84,description:'A stained cloth lies on the office floor.',title:'Cloth under the desk',detail:'Dust on one edge suggests it was dragged across the floor.',time:'23:22'}
 ]},
 {id:'harbour',name:'Harbour',subtitle:'The quay after the fishing boats return',image:'/assets/harbour.jpg',placements:[
  {assetId:'frayed-rope',x:58,y:76,description:'A cut length of rope lies near the mooring post.',title:'Cut mooring rope',detail:'The frayed end is newer than the weathered outer fibers.',time:'22:05'},
  {assetId:'crowbar',x:25,y:71,description:'A worn crowbar was left on the dockside workbench.',title:'Crowbar on the quay',detail:'Fresh paint flecks cling to its hooked end.',time:'22:09'},
  {assetId:'umbrella',x:82,y:84,description:'A folded, rain-soaked umbrella rests on the quay.'}
 ]},
 {id:'old-well',name:'Old well',subtitle:'A stone well behind an abandoned cottage',image:'/assets/old-well.jpg',placements:[
  {assetId:'frayed-rope',x:48,y:70,description:'A loose length of rope lies beside the well.',title:'Rope by the well',detail:'It has been cut separately from the rope on the winch.',time:'19:42'},
  {assetId:'stained-cloth',x:72,y:82,description:'A folded cloth was left on the ground beyond the well.',title:'Stained cloth',detail:'The cloth bears traces of old soil and a dark reddish stain.',time:'19:45'},
  {assetId:'blood-smear',x:34,y:84,description:'A narrow stain marks the flagstones.',title:'Stain by the well',detail:'It stops at the edge of the stonework.',time:'19:48'}
 ]},
 {id:'forest',name:'Forest path',subtitle:'A wet trail beyond the last house',image:'/assets/forest.jpg',placements:[
  {assetId:'torn-fabric',x:41,y:75,description:'A piece of fabric is snagged on a root beside the path.',title:'Fabric on the trail',detail:'The torn edge is fresh and carries a little forest soil.',time:'18:36'},
  {assetId:'knife',x:67,y:86,description:'A stained knife lies in the leaf litter.',title:'Knife on the path',detail:'The handle has fresh scratches under the mud.',time:'18:40'},
  {assetId:'blood-smear',x:56,y:80,description:'A dark smear crosses the damp path.',title:'Path stain',detail:'The smear leads deeper between the trees.',time:'18:43'}
 ]},
 {id:'house-backyard',name:'House backyard',subtitle:'The rear garden after rainfall',image:'/assets/house-backyard.jpg',placements:[
  {assetId:'umbrella',x:23,y:71,description:'A folded umbrella was left on the garden table.'},
  {assetId:'handgun',x:67,y:79,description:'An inert handgun prop lies on the paving beside the muddy path.',title:'Handgun on the paving',detail:'The exterior has traces of garden soil along one side.',time:'20:16'},
  {assetId:'stained-cloth',x:82,y:87,description:'A stained cloth was left near the shed path.',title:'Cloth in the garden',detail:'One corner holds a fragment of dried leaf.',time:'20:19'}
 ]}
];

export function makePresetScene(presetId:string,id=uid()):Scene{
 const preset=scenePresets.find(p=>p.id===presetId);
 if(!preset)throw new Error('Unknown scene preset: '+presetId);
 return {id,name:preset.name,subtitle:preset.subtitle,image:preset.image,objects:preset.placements.map(p=>{
  const asset=assets.find(a=>a.id===p.assetId)!;
  const object=makeObject(asset,p.x,p.y);
  return {...object,description:p.description||object.description,evidence:{...object.evidence,title:p.title||object.evidence.title,detail:p.detail||object.evidence.detail,time:p.time||object.evidence.time}};
 })};
}
