import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {outputs,serialize,dataDir} from '../scripts/catalog-lib.mjs';

test('server catalog and sample cases are in sync with the TypeScript source',()=>{
 for(const [file,value] of Object.entries(outputs())){
  const onDisk=readFileSync(new URL(file,dataDir),'utf8');
  assert.equal(onDisk,serialize(value),file+' is stale. Run: npm run catalog:export');
 }
});

test('every catalog scene has slots in bounds and known sprites',()=>{
 const {scenes,props}=outputs()['catalog.json'];
 assert.ok(scenes.length>=10);
 for(const s of scenes){
  assert.ok(s.slots.length>=5,s.id+' needs at least five slots');
  for(const slot of s.slots)assert.ok(slot.x>=0&&slot.x<=100&&slot.y>=0&&slot.y<=100,s.id+' slot out of bounds');
 }
 assert.ok(props.some(p=>p.role==='clue')&&props.some(p=>p.role==='decoration'));
});
