import {writeFileSync} from 'node:fs';
import {outputs,serialize,dataDir} from './catalog-lib.mjs';

for(const [file,value] of Object.entries(outputs())){
 writeFileSync(new URL(file,dataDir),serialize(value));
 console.log('wrote server/app/data/'+file);
}
