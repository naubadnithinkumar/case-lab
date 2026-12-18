import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {assets,makeObject,allEvidence,backgrounds,scenePresets} from '../src/scene-model.ts';

const propDirectory=new URL('../public/assets/props/',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('render-manifest.json',propDirectory),'utf8'));
const expectedIds=[
 'key-ring','wallet','wristwatch','broken-spectacles','sunglasses','handbag',
 'briefcase','id-badge','glove','coffee-mug','drinking-glass',
 'water-bottle','bottle-cap','thermos','flashlight','tissue-box',
 'crumpled-note','open-envelope','newspaper','receipt','scattered-papers',
 'torn-photograph','pen','usb-drive','spent-casing','broken-glass',
 'mud-trail','overturned-wastebasket','evidence-marker',
 'evidence-bag','fingerprint-brush','measuring-ruler',
];

// Read the actual WebP extended header, rather than relying on the extension.
function webpInfo(id){
 const bytes=readFileSync(new URL(id+'.webp',propDirectory));
 assert.equal(bytes.toString('ascii',0,4),'RIFF',id);
 assert.equal(bytes.toString('ascii',8,12),'WEBP',id);
 assert.equal(bytes.toString('ascii',12,16),'VP8X',id+' has an extended header');
 return {alpha:Boolean(bytes[20]&0x10),width:bytes.readUIntLE(24,3)+1,height:bytes.readUIntLE(27,3)+1,bytes:bytes.length};
}

test('all 32 procedural props are registered once, with unique asset IDs',()=>{
 assert.equal(expectedIds.length,32);
 assert.deepEqual(Object.keys(manifest).sort(),[...expectedIds].sort());
 assert.equal(new Set(assets.map(a=>a.id)).size,assets.length);
 for(const id of expectedIds){
  const asset=assets.find(a=>a.id===id);
  assert.ok(asset,id+' exists in the editor library');
  assert.equal(asset.sprite,'/assets/props/'+id+'.webp');
 }
});

test('every registered sprite exists and each current WebP prop is discoverable',()=>{
 for(const a of assets.filter(a=>a.sprite))assert.ok(readFileSync(new URL(a.sprite.slice(1),new URL('../public/',import.meta.url))).length,a.id);
 const registered=new Set(assets.filter(a=>a.sprite).map(a=>a.sprite.split('/').pop()));
 const legacy=new Set(['baseball-cap.webp','handgun.webp','umbrella.webp','shoeprint.webp']);
 for(const file of readdirSync(propDirectory).filter(f=>f.endsWith('.webp')))assert.ok(registered.has(file)||legacy.has(file),file+' is registered or retained for old saved scenes');
 assert.equal(assets.some(a=>a.id==='shoeprint'),false,'stylized shoeprint is no longer offered');
});

test('new sprites are transparent WebP cutouts with sufficient detail and bounded size',()=>{
 let totalBytes=0;
 for(const id of expectedIds){
  const info=webpInfo(id);
  assert.ok(info.alpha,id+' preserves transparency');
  assert.equal(info.width,manifest[id].width,id+' width');
  assert.equal(info.height,manifest[id].height,id+' height');
  assert.ok(Math.max(info.width,info.height)>=500,id+' has at least 500 pixels of detail');
  assert.ok(info.bytes<200_000,id+' is optimized for the browser');
  totalBytes+=info.bytes;
 }
 assert.ok(totalBytes<2_000_000,'the full collection is smaller than 2 MB');
});

test('new props retain their image proportions on the 16:9 scene canvas',()=>{
 for(const id of expectedIds){
  const asset=assets.find(a=>a.id===id);
  const pixels=manifest[id];
  const expectedHeight=asset.width*16/9*pixels.height/pixels.width;
  assert.ok(Math.abs(asset.height-expectedHeight)<=.051,id+' does not stretch');
 }
});

test('new physical clues are collectible; investigation tools and set dressing are decorative',()=>{
 const decorations=new Set(['tissue-box','overturned-wastebasket','evidence-marker','fingerprint-brush','measuring-ruler']);
 for(const id of expectedIds){
  const asset=assets.find(a=>a.id===id);
  const object=makeObject(asset,50,50);
  const evidence=allEvidence({scenes:[{objects:[object]}]});
  assert.equal(object.behavior,decorations.has(id)?'decoration':'clue',id);
  assert.equal(evidence.length,decorations.has(id)?0:1,id);
  assert.equal(object.sprite,asset.sprite);
 }
});

test('the transparent photo props preserve detail and the scene images are selectable',()=>{
 const ids=['cassette-recorder','access-lanyard','motel-key','film-camera','transit-map','film-canister','padlock-chain','evidence-tape'];
 for(const id of ids){
  const asset=assets.find(a=>a.id===id);
  assert.ok(asset,id+' is in the library');
  assert.equal(asset.sprite,'/assets/props/'+id+'.png');
  const bytes=readFileSync(new URL(asset.sprite.slice(1),new URL('../public/',import.meta.url)));
  assert.equal(bytes.toString('hex',0,8),'89504e470d0a1a0a',id+' is a PNG');
  assert.equal(bytes[25],6,id+' has an alpha channel');
  assert.ok(bytes.readUInt32BE(16)>=750,id+' retains enough image detail');
  assert.ok(Math.abs(asset.height-asset.width*16/9)<.051,id+' keeps its proportions');
 }
 assert.equal(assets.find(a=>a.id==='evidence-tape').behavior,'decoration');
 const photoProps={
  'baseball-cap':[800,533],handgun:[800,533],umbrella:[800,533],knife:[800,400],
  'blood-smear':[800,266],'torn-fabric':[800,533],'frayed-rope':[800,533],
  crowbar:[800,533],'stained-cloth':[800,533]
 };
 for(const [id,[width,height]] of Object.entries(photoProps)){
  const asset=assets.find(a=>a.id===id);
  assert.ok(asset,id+' is in the library');
  assert.equal(asset.sprite,'/assets/props/'+id+'.png');
  const bytes=readFileSync(new URL(asset.sprite.slice(1),new URL('../public/',import.meta.url)));
  assert.equal(bytes.toString('hex',0,8),'89504e470d0a1a0a',id+' is a PNG');
  assert.equal(bytes[25],6,id+' retains transparency');
  assert.equal(bytes.readUInt32BE(16),width,id+' width');
  assert.equal(bytes.readUInt32BE(20),height,id+' height');
  assert.ok(Math.abs(asset.height-asset.width*16/9*height/width)<=.051,id+' keeps its proportions');
 }
 assert.equal(assets.find(a=>a.id==='umbrella').behavior,'decoration');
 assert.equal(scenePresets.length,11);
 for(const preset of scenePresets){
  assert.ok(backgrounds.some(b=>b.src===preset.image),preset.name+' is selectable as a background');
  const bytes=readFileSync(new URL(preset.image.slice(1),new URL('../public/',import.meta.url)));
  assert.equal(bytes.toString('hex',0,2),'ffd8',preset.name+' has a JPEG background');
 }
});
