(()=>{
class Em{constructor(){this.h={}}on(e,f){(this.h[e]=this.h[e]||[]).push(f);return this}emit(e,...a){(this.h[e]||[]).slice().forEach(f=>{try{f(...a)}catch(x){console.error('handler',e,x)}})}}
const send=m=>window.__mpSend(JSON.stringify(m));
let ME=null;const rnd=()=>Math.random().toString(36).slice(2,9);
class DataConn extends Em{constructor(p,peer,cid){super();this.p=p;this.peer=peer;this.connectionId=cid;this.open=false}
 send(m){send({t:'data',to:this.peer,from:this.p.id,cid:this.connectionId,m})}
 close(){if(this._c)return;this._c=true;this.open=false;send({t:'dclose',to:this.peer,from:this.p.id,cid:this.connectionId});this.emit('close')}}
class MediaConn extends Em{constructor(p,peer,cid,metadata){super();this.p=p;this.peer=peer;this.connectionId=cid;this.metadata=metadata;this.peerConnection={_s:[{track:{kind:'audio'},replaceTrack(t){this.track=t;return Promise.resolve()}}],getSenders(){return this._s}}}
 answer(){send({t:'answer',to:this.peer,from:this.p.id,cid:this.connectionId});setTimeout(()=>this.emit('stream',new MediaStream()),20)}
 close(){if(this._c)return;this._c=true;send({t:'mclose',to:this.peer,from:this.p.id,cid:this.connectionId});this.emit('close')}}
window.Peer=class extends Em{constructor(id){super();this.id=id||('p'+rnd());this.destroyed=false;this.open=false;this.d={};this.m={};this.pend={};
  ME=this;window.__mpWho(this.id).then(taken=>{if(taken){const e=new Error('ID taken');e.type='unavailable-id';this.emit('error',e)}else{this.open=true;this.emit('open',this.id)}})}
 connect(id){const c=new DataConn(this,id,'dc_'+rnd());this.d[c.connectionId]=c;send({t:'conn',to:id,from:this.id,cid:c.connectionId});return c}
 call(id,stream,o){const c=new MediaConn(this,id,'mc_'+rnd(),o&&o.metadata);this.m[c.connectionId]=c;send({t:'call',to:id,from:this.id,cid:c.connectionId,metadata:c.metadata});return c}
 destroy(){this.destroyed=true;window.__mpBye(this.id);for(const c of Object.values(this.d))c.close();ME=null}
 reconnect(){}};
window.__mpRecv=s=>{const m=JSON.parse(s);const p=ME;if(!p||p.id!==m.to)return;
 switch(m.t){
 case 'conn':{const c=new DataConn(p,m.from,m.cid);c.open=true;p.d[m.cid]=c;p.emit('connection',c);setTimeout(()=>{c.emit('open');send({t:'connack',to:m.from,from:p.id,cid:m.cid})},10);break}
 case 'connack':{const c=p.d[m.cid];if(c){c.open=true;c.emit('open')}break}
 case 'data':{const c=p.d[m.cid];if(c)c.emit('data',m.m);break}
 case 'dclose':{const c=p.d[m.cid];if(c&&!c._c){c._c=true;c.open=false;c.emit('close')}break}
 case 'call':{const c=new MediaConn(p,m.from,m.cid,m.metadata);p.m[m.cid]=c;p.emit('call',c);break}
 case 'answer':{const c=p.m[m.cid];if(c)c.emit('stream',new MediaStream());break}
 case 'mclose':{const c=p.m[m.cid];if(c&&!c._c){c._c=true;c.emit('close')}break}
 case 'unavail':{const e=new Error('Could not connect to peer '+m.target);e.type='peer-unavailable';p.emit('error',e);break}
 }};
window.__mpHalfClose=()=>{const p=ME;const late=[];for(const c of Object.values(p.d)){if(c._c)continue;c._c=true;c.open=false;late.push({t:'dclose',to:c.peer,from:p.id,cid:c.connectionId});c.emit('close')}window.__mpLate=()=>late.forEach(send);return late.length};
})();
