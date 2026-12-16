/* Owned frontend unit fixtures. This is not native Coherent acceptance. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let clicks=0,focused=null;
const element={disabled:false,scrollTop:0,clientHeight:36,scrollHeight:36,textContent:'Continue',
 getBoundingClientRect(){return {left:10,top:20,width:98,height:36,right:108,bottom:56};},
 scrollIntoView(){},focus(){focused=this;context.document.activeElement=this;}};
let visible=true,count=1,tag='BUTTON',attributes={},classes=new Set();
function $(selector){return {0:element,length:count,is(query){return visible&&(query!==':visible:enabled'||(tag==='BUTTON'&&!element.disabled));},attr(key){return attributes[key];},hasClass(key){return classes.has(key);},trigger(){clicks++;},text(){return element.textContent;},
 map(fn){return {get(){return Array.from({length:count},()=>fn.call(element));}};}};}
$.Event=(type,data)=>({type,...data});
let registered=null;
const context={MSUUIScreen:function(){},registerScreen(name,instance){registered={name,instance};},$,getComputedStyle(){return {overflow:'hidden',fontSize:'14px'};},document:{activeElement:null},window:{},SQ:{call(){throw Error('unexpected transport in frontend unit');}}};
vm.createContext(context);vm.runInContext(fs.readFileSync('mod/ui/mods/agent_bridge/bridge.js','utf8'),context);
const screen=new context.AgentBridgeScreen();
assert.equal(registered.name,'AgentBridgeScreen');assert.ok(registered.instance instanceof context.AgentBridgeScreen);
function action(name,args={}){return screen.frontend({Action:name,Args:args});}
assert.equal(action('ui.click',{Selector:'#sample'}).Dispatched,true);assert.equal(clicks,1);
element.disabled=true;assert.throws(()=>action('ui.click',{Selector:'#sample'}));assert.equal(clicks,1);
element.disabled=false;visible=false;assert.throws(()=>action('ui.click',{Selector:'#sample'}));visible=true;
tag='DIV';assert.equal(action('ui.click',{Selector:'#native-div'}).Dispatched,true);assert.equal(clicks,2);
attributes.disabled='disabled';assert.throws(()=>action('ui.click',{Selector:'#native-div'}));assert.equal(action('ui.inspect',{})[0].Disabled,true);delete attributes.disabled;
attributes['aria-disabled']='true';assert.throws(()=>action('ui.click',{Selector:'#native-div'}));delete attributes['aria-disabled'];
classes.add('is-disabled');assert.throws(()=>action('ui.click',{Selector:'#native-div'}));classes.clear();
count=2;assert.throws(()=>action('ui.click',{Selector:'.ambiguous'}));count=1;
assert.equal(action('ui.inspect',{Selector:'#sample'})[0].Box.W,98);
assert.equal(action('ui.focus',{Selector:'#sample'}).Focused,true);assert.equal(focused,element);
assert.equal(action('ui.scroll',{Selector:'#sample',Top:20}).Top,20);
count=301;assert.throws(()=>action('ui.inspect',{}));count=1;
assert.throws(()=>action('unknown',{}));
const plain=screen.plainResult.bind(screen),cycle={};cycle.self=cycle;
for(const bad of [cycle,{fn(){}},{nested:undefined},new Date(),NaN,Infinity,'\ud800'])assert.throws(()=>plain(bad));
assert.equal(plain(undefined),null);
const repeated={value:'café'};const detached=plain({a:repeated,b:repeated});
assert.equal(detached.a.value,'café');assert.notEqual(detached.a,repeated);assert.notEqual(detached.a,detached.b);
assert.throws(()=>plain('界'.repeat(43691))); // UTF-8 bytes, not JS code units.
assert.throws(()=>plain(Array(8192).fill(0)));
assert.throws(()=>plain(Array(5).fill('x'.repeat(131072)))); // Aggregate payload bound.
let deep=null;for(let i=0;i<13;i++)deep=[deep];assert.throws(()=>plain(deep));
const protoKey=plain(JSON.parse('{"__proto__":{"owned":true}}'));
assert.equal(Object.prototype.hasOwnProperty.call(protoKey,'__proto__'),true);assert.equal(protoKey.owned,undefined);
// Heartbeats remain independent while a native action awaits acknowledgement.
let polls=0,heartbeats=0,pendingReply=null,timers=[];
context.setTimeout=fn=>timers.push(fn);
context.SQ.call=(handle,method,args,reply)=>{
 if(method==='onBridgeStatus')return reply({Session:'sample',Epoch:1});
 if(method==='onBridgeCommand'){pendingReply=reply;return;}
 throw Error('Unexpected native method '+method);
};
const frontendCodes=['return {bad:function(){}};','throw String.fromCharCode(0xD800);','throw {message:{toString:function(){throw Error("broken error");}}};','return {good:true};'];
$.ajax=options=>{
 if(options.url.includes('/heartbeat')){heartbeats++;options.complete();return;}
 if(options.url.includes('/poll')){polls++;options.success({Action:'sample.action',Args:{}});return;}
 if(options.url.includes('/result')){options.complete();return;}
 throw Error('Unexpected endpoint');
};
screen.mSQHandle=1;screen.begin({Port:1234,Token:'test',Session:'sample'});
assert.equal(polls,1);assert.equal(heartbeats,1);
timers.shift()();assert.equal(polls,1);assert.equal(heartbeats,2);
pendingReply({Success:true,Result:{}});timers.shift()();assert.equal(polls,2);
// Invalid frontend data is refused before SQ marshalling and releases polling.
timers=[];const replies=[],published=[];let sample=0;
context.SQ.call=(handle,method,args,reply)=>{
 if(method==='onBridgeStatus')return reply({Session:'sample',Epoch:1});
 if(method==='onBridgeCommand')return reply({Frontend:true});
 if(method==='onBridgeFrontend'){replies.push(args);return reply({Success:args.Success,Result:args.Result,Error:args.Error});}
 throw Error('Unexpected native method '+method);
};
$.ajax=options=>{
 if(options.url.includes('/heartbeat'))return options.complete();
 if(options.url.includes('/poll'))return options.success({Action:'dev.js',Args:{Code:frontendCodes[sample++]}});
 if(options.url.includes('/result')){published.push(JSON.parse(options.data));return options.complete();}
 throw Error('Unexpected endpoint');
};
screen.begin({Port:1234,Token:'test',Session:'sample'});
assert.equal(replies[0].Success,false);assert.equal(replies[0].Result,null);assert.match(replies[0].Error,/detached plain data/);
timers.shift()();assert.equal(replies[1].Success,false);assert.equal(replies[1].Error,'Frontend action failed');
timers.shift()();assert.equal(replies[2].Success,false);assert.equal(replies[2].Error,'Frontend action failed');
timers.shift()();assert.equal(replies[3].Success,true);assert.equal(published[3].Result.good,true);
// Fixed menu routes have their own explicit capability and lifecycle lease.
let popupCreates=0,popupInvalidations=0;
context.AgentBridgeMenuPopup=function(owner){popupCreates++;this.inspect=()=>({State:'Full'});this.validate=()=>({Validated:true});this.status=()=>({State:'Settled'});this.invalidate=()=>popupInvalidations++;};
const menuScreen=new context.AgentBridgeScreen();menuScreen.mSQHandle=null;
assert.throws(()=>menuScreen.frontend({Action:'menu.msu_updates.inspect',Args:{}}));assert.equal(popupCreates,0);
menuScreen.begin({AllowScripts:true,Port:1,Token:'fixture'});
assert.throws(()=>menuScreen.frontend({Action:'menu.msu_updates.inspect',Args:{}}));assert.equal(popupCreates,0);
menuScreen.begin({AllowMSUUpdates:true,Port:1,Token:'fixture'});
assert.equal(menuScreen.frontend({Action:'menu.msu_updates.inspect',Args:{}}).State,'Full');
assert.equal(menuScreen.frontend({Action:'menu.msu_updates.ack',Args:{Snapshot:'opaque'}}).Validated,true);
assert.equal(menuScreen.frontend({Action:'menu.msu_updates.status',Args:{Snapshot:'opaque'}}).State,'Settled');assert.equal(popupCreates,1);
menuScreen.begin({AllowMSUUpdates:false,Port:1,Token:'fixture'});assert.equal(popupInvalidations,1);
assert.throws(()=>menuScreen.frontend({Action:'menu.msu_updates.inspect',Args:{}}));
menuScreen.mContainer={remove(){}};menuScreen.destroyDIV();assert.equal(popupInvalidations,2);
console.log('FRONTEND PASS: dispatch, no hidden/disabled/ambiguous clicks, geometry, focus, scrolling and bounds');
