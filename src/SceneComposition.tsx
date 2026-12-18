import React from 'react';
import {Check,DoorOpen,Target} from 'lucide-react';
import {Scene,SceneObject,behaviorOf,isClue,lightingFilter,transformOf,spriteTransform} from './scene-model';
export function SceneBackdrop({scene}:{scene:Scene}){
 return <div className="composition-backdrop" style={{backgroundImage:scene.image?'url("'+scene.image+'")':undefined,filter:lightingFilter(scene)}}/>;
}
export function SceneVignette({scene}:{scene:Scene}){return <div className="composition-vignette" style={{boxShadow:'inset 0 0 '+(scene.vignette??0)*1.25+'px '+(scene.vignette??0)*.2+'px rgba(0,0,0,.9)'}}/>}
export function Sprite({object,scene}:{object:SceneObject;scene:Scene}){
 const surfaceDecal=object.sprite&&/\/(blood-smear\.png|mud-trail\.webp|shoeprint\.webp)$/.test(object.sprite);
 const contactShadow=object.sprite&&!surfaceDecal?' drop-shadow(1px 2px 2px rgba(0,0,0,.38))':'';
 return object.sprite?<img draggable={false} className="object-sprite" src={object.sprite} alt="" style={{transform:object.flipX?'scaleX(-1)':'none',opacity:(object.opacity??100)/100,filter:lightingFilter(scene)+contactShadow}}/>:null;
}
export function PlayerScene({scene,collected,onOpen,onNavigate,Icon,showMarkers=true}:{scene:Scene;collected:string[];onOpen:(o:SceneObject)=>void;onNavigate:(id:string)=>void;Icon:any;showMarkers?:boolean}){
 return <div className="location-image composed-scene"><SceneBackdrop scene={scene}/>{scene.objects.map((o,i)=>{
 if(o.hidden)return null;
 const kind=behaviorOf(o),t=transformOf(o),found=collected.includes(o.evidence.id);const style={left:o.x+'%',top:o.y+'%',width:t.width+'%',height:t.height+'%',transform:spriteTransform(o),zIndex:i+2};
 const activate=()=>kind==='exit'?onNavigate(o.destination||''):onOpen(o);
 if(kind==='decoration')return o.sprite?<div key={o.id} className="placed-prop" style={style}><Sprite object={o} scene={scene}/></div>:null;
 if(o.sprite)return <button key={o.id} type="button" className={'placed-prop interactive-prop '+(found?'found':'')+(showMarkers?' markers':'')} style={style} onClick={activate} aria-label={(kind==='exit'?'Go to ':'Inspect ')+o.name}><Sprite object={o} scene={scene}/><span className="prop-label" style={{transform:'translateX(-50%) rotate('+(-t.rotation)+'deg)'}}>{kind==='exit'?<DoorOpen size={14}/>:found?<Check size={14}/>:<Icon type={o.type} size={14}/>} {o.name}</span></button>;
 return <button key={o.id} type="button" className={'hotspot '+(found?'found':'')+(o.requires&&!collected.includes(o.requires)?' gated':'')+(!showMarkers?' subtle-hotspot':'')} style={{left:o.x+'%',top:o.y+'%',zIndex:i+2}} onClick={activate} aria-label={(kind==='exit'?'Go to ':'Inspect ')+o.name}><span>{kind==='exit'?<DoorOpen size={18}/>:found?<Check size={18}/>:<Icon type={o.type} size={18}/>}</span><b>{o.name}</b></button>
 })}<SceneVignette scene={scene}/><div className="scene-caption"><Target size={15}/> Select an object to inspect it</div></div>;
}
