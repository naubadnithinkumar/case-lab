import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {caseIssues} from '../src/scene-model.ts';

// The same fixtures run against server/app/case_validation.py (server/tests/test_case_validation.py).
const fixtures=JSON.parse(readFileSync(new URL('./fixtures/case-issues.json',import.meta.url),'utf8'));

for(const f of fixtures){
 test('caseIssues parity: '+f.name,()=>{
  const c={description:'',location:'',difficulty:'Easy',duration:'',answer:'',published:false,...f.case};
  c.scenes=c.scenes.map(s=>({subtitle:'',image:'',...s,objects:s.objects.map(o=>({type:'prop',x:0,y:0,description:'',locked:false,password:'',...o}))}));
  assert.deepEqual(caseIssues(c),f.issues);
 });
}
