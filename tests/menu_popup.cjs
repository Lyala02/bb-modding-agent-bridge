/* Owned structural DOM fixtures. No native Coherent or shipped-source acceptance. */
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const source = fs.readFileSync('mod/ui/mods/agent_bridge/menu_popup.js', 'utf8');
let passed = 0;
function test(name, run) { run(); passed++; }
function fixture() {
    const observers = [], notifications = [];
    let now = 10000, hideCalls = 0;
    const escape = value => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
    function notify(node, details = {}) {
        const record = Object.assign({type:'childList',target:node,attributeName:null,attributeNamespace:null,oldValue:null,addedNodes:[],removedNodes:[]},details);
        notifications.push(record);
        for (const observer of observers) {
            const registration = observer.targets.find(target => (target.node === node || (target.options.subtree && target.node.contains(node))) && target.options[record.type === 'attributes' ? 'attributes' : record.type === 'characterData' ? 'characterData' : 'childList']);
            if (!registration || (record.type === 'attributes' && registration.options.attributeFilter && !registration.options.attributeFilter.includes(record.attributeName))) continue;
            const copy = Object.assign({},record);
            if ((record.type === 'attributes' && !registration.options.attributeOldValue) || (record.type === 'characterData' && !registration.options.characterDataOldValue)) copy.oldValue = null;
            observer.records.push(copy);
        }
    }
    class Element {
        constructor(tag = 'div', classes = '') { this.nodeType = 1; this.tagName = tag.toUpperCase(); this.attributes = {}; this.childNodes = []; this.parentNode = null; this._class = classes; this.style = {display:'block',visibility:'visible',opacity:'1'}; this.disabled = false; this.width = 100; this.height = 30; }
        get className() { return this._class; }
        set className(value) { const oldValue=this.getAttribute('class');this._class=String(value);notify(this,{type:'attributes',attributeName:'class',oldValue}); }
        append(...nodes) { for (const node of nodes) { if (node.parentNode) node.parentNode.remove(node); node.parentNode = this; this.childNodes.push(node); } notify(this,{addedNodes:nodes}); return this; }
        remove(node) { this.childNodes.splice(this.childNodes.indexOf(node), 1); node.parentNode = null; notify(this,{removedNodes:[node]}); }
        contains(node) { for (let item = node; item; item = item.parentNode) if (item === this) return true; return false; }
        getAttribute(name) { return name==='class' ? this._class : Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
        setAttribute(name, value) { const oldValue=this.getAttribute(name);if(name==='class')this._class=String(value);else this.attributes[name]=String(value);notify(this,{type:'attributes',attributeName:name,oldValue}); }
        removeAttribute(name) { const oldValue=this.getAttribute(name);if(name==='class')this._class='';else delete this.attributes[name];if(oldValue!==null)notify(this,{type:'attributes',attributeName:name,oldValue}); }
        get textContent() { return this.childNodes.map(node => node.nodeType === 3 ? node.nodeValue : node.textContent).join(''); }
        set textContent(value) { const removedNodes=this.childNodes.slice();for(const node of removedNodes)node.parentNode=null;this.childNodes=[{nodeType:3,nodeValue:String(value),parentNode:this}];notify(this,{addedNodes:this.childNodes.slice(),removedNodes}); }
        get innerHTML() { return this.childNodes.map(node => node.nodeType === 3 ? escape(node.nodeValue) : node.outerHTML).join(''); }
        get outerHTML() { return '<' + this.tagName + ' class="' + escape(this.className) + '"' + Object.keys(this.attributes).map(key => ' ' + key + '="' + escape(this.attributes[key]) + '"').join('') + '>' + this.innerHTML + '</' + this.tagName + '>'; }
        getElementsByTagName() { const found = []; function visit(node) { for (const child of node.childNodes) if (child.nodeType === 1) { found.push(child); visit(child); } } visit(this); return found; }
        getBoundingClientRect() { return {width:this.width,height:this.height}; }
        cloneNode(deep) { const copy=new Element(this.tagName,this._class);copy.attributes=Object.assign({},this.attributes);copy.style=Object.assign({},this.style);copy.disabled=this.disabled;copy.width=this.width;copy.height=this.height;if(deep)copy.childNodes=this.childNodes.map(node=>{const child=node.nodeType===1?node.cloneNode(true):{nodeType:node.nodeType,nodeValue:node.nodeValue};child.parentNode=copy;return child;});return copy; }
    }
    class Observer {
        constructor(callback) { this.callback = callback; this.targets = []; this.records = []; observers.push(this); }
        observe(node, options) { const prior=this.targets.find(target=>target.node===node);if(prior)prior.options=Object.assign({},options);else this.targets.push({node,options:Object.assign({},options)}); }
        disconnect() { this.targets = []; this.records = []; }
        takeRecords() { return this.records.splice(0); }
    }
    const el = (classes, text, tag) => { const node = new Element(tag, classes); if (text !== undefined) node.textContent = text; return node; };
    const doc = el('document'), root = el('root-screen'), container = el('msu-popup ui-control dialog'), small = el('msu-popup-small msu-popup-main-menu-screen'), header = el('header'), title = el('title', 'Info Popup'), listWrapper = el('content-container'), list = el('scroll-container'), footer = el('footer'), button = el('ui-control button-1 text-font-normal ok-button'), label = el('label', 'Ok', 'span');
    doc.append(root); root.append(container, small); container.append(header, listWrapper, footer); header.append(title); listWrapper.append(list); footer.append(button); button.append(label); small.style.display = 'none';
    function row(name = 'Example Framework', from = '0.6.0', to = '0.6.1', notes = true) {
        const row = el('msu-mod-info-container'), nameNode = el('msu-mod-name-row title', name), versionRow = el('msu-mod-version-row'), version = el('msu-mod-version-info text-font-normal'), colored = el('', to, 'span');
        version.append({nodeType:3,nodeValue:from + ' => ',parentNode:null}, colored, {nodeType:3,nodeValue:' (Update Available)',parentNode:null});
        versionRow.append(version, el('l-source-button').append(el('ui-control button'))); row.append(nameNode, versionRow);
        if (notes) row.append(el('description-font-normal font-color-description', 'Click to hide patch notes'), el('msu-mod-info-description description-font-normal font-color-description', 'Improved compatibility.'));
        row.append(el('msu-popup-is-new-symbol'));
        return {row,name:nameNode,versionRow,version,colored};
    }
    const initial = row(); list.append(initial.row);
    const collection = node => ({0:node,length:1});
    const popup = {mID:'MSUPopup',mSQHandle:42,mState:{None:0,Small:1,Full:2},mCurrentState:2,mContainer:collection(container),mSmallContainer:collection(small),mHeaderContainer:collection(header),mListContainer:collection(listWrapper),mContentContainer:null,mTitle:collection(title),mListScrollContainer:collection(list),mFooterContainer:collection(footer),mOkButton:Object.assign(collection(button), {findButtonText() { return collection(label); }}),hide() { hideCalls++; this.mCurrentState = 1; }};
    const owner = {mGeneration:3}, context = {MSU:{Popup:popup},Screens:{MSUPopup:popup},document:{documentElement:doc,createElement:tag=>new Element(tag)},getComputedStyle:node => node.style,MutationObserver:Observer,Date:{now:() => now}};
    vm.createContext(context); vm.runInContext(source, context);
    const helper = new context.AgentBridgeMenuPopup(owner);
    function style(node, name, value) { const oldValue=node.getAttribute('style');node.style[name]=value;node.attributes.style=Object.keys(node.style).sort().map(key=>key+': '+node.style[key]+';').join(' ');notify(node,{type:'attributes',attributeName:'style',oldValue}); }
    return {context,helper,owner,popup,container,small,header,listWrapper,title,list,footer,button,label,root,initial,row,el,notify,style,observers,notifications,inspect:() => helper.inspect({}),get hideCalls() { return hideCalls; },tick(ms) { now += ms; },flush() { for (const observer of observers) if (observer.records.length) { const records = observer.takeRecords(); observer.callback(records); } },nativeHide() { popup.hide(); },settle() { popup.mCurrentState = 1; style(container,'display','none'); style(small,'display','block'); style(small,'opacity','1'); }};
}
function scrollbar(f) {
    const nodes={};
    const part=(role,...children)=>{const node=f.el(role);nodes[role]=node;if(children.length)node.append(...children);return node;};
    const vertical=part('aciSb_bar_v',part('aciSb_arrow_t'),part('aciSb_space_t'),part('aciSb_track_v',part('aciSb_track_t'),part('aciSb_drag_vc',part('aciSb_drag_t'),part('aciSb_drag_v',part('aciSb_drag_vg')),part('aciSb_drag_b')),part('aciSb_track_b')),part('aciSb_space_b'),part('aciSb_arrow_b'));
    const horizontal=part('aciSb_bar_h',part('aciSb_arrow_l'),part('aciSb_space_l'),part('aciSb_track_h',part('aciSb_track_l'),part('aciSb_drag_hc',part('aciSb_drag_l'),part('aciSb_drag_h',part('aciSb_drag_hg')),part('aciSb_drag_r')),part('aciSb_track_r')),part('aciSb_space_r'),part('aciSb_arrow_r'));
    f.listWrapper.remove(f.list);const viewport=part('aciSb_cnt',f.list),resize=part('aciSb_resize');f.listWrapper.className+=' ui-control list aciScrollBar';f.listWrapper.append(viewport,vertical,horizontal,resize);
    return {nodes,viewport,vertical,horizontal,resize,layout:[f.listWrapper,...Object.values(nodes)],bars:[vertical,horizontal]};
}
function refuses(change, action = f => f.inspect()) { const f = fixture(); change(f); assert.throws(() => action(f)); assert.equal(f.hideCalls, 0); }
test('fixed update snapshot is bounded plain data and inspection has no effect', () => {
    const f = fixture(), result = f.inspect();
    assert.deepEqual(JSON.parse(JSON.stringify(result)), {Snapshot:'msu-update:3:1',Generation:3,Title:'Info Popup',Updates:[{Name:'Example Framework',Version:'0.6.0 => 0.6.1 (Update Available)'}],State:'Full'});
    assert.equal(f.hideCalls, 0);
    assert.equal(f.observers[0].targets.length, 3);
});
test('all fixed operations reject unknown argument fields', () => {
    for (const args of [null, [], 'x', {Selector:'button'}, {Code:'anything'}, {Snapshot:'msu-update:3:1'}]) { const f = fixture(); assert.throws(() => f.helper.inspect(args)); }
    for (const args of [{}, {Snapshot:3}, {Snapshot:'wrong'}, {Snapshot:'msu-update:3:1',Selector:'button'}]) { const f = fixture(); f.inspect(); assert.throws(() => f.helper.validate(args)); }
});
for (const [name, change] of [
    ['missing observer', f => { delete f.context.MutationObserver; }],
    ['null observer', f => { f.context.MutationObserver=null; }],
    ['plain-object observer', f => { f.context.MutationObserver={}; }],
    ['nonconstructible observer', f => { f.context.MutationObserver=()=>{}; }],
    ['different genuine singleton', f => { f.context.Screens.MSUPopup = {}; }],
    ['disconnected singleton', f => { f.popup.mSQHandle = null; }],
    ['wrong native popup identity', f => { f.popup.mID = 'OtherPopup'; }],
    ['Small state', f => { f.popup.mCurrentState = 1; }],
    ['None state', f => { f.popup.mCurrentState = 0; }],
    ['hidden full container', f => { f.container.style.display = 'none'; }],
    ['animating full container', f => { f.container.style.opacity = '0.5'; }],
    ['hidden ancestor', f => { f.root.style.visibility = 'hidden'; }],
    ['small container also visible', f => { f.small.style.display = 'block'; }],
    ['hidden OK', f => { f.button.style.display = 'none'; }],
    ['zero-size OK', f => { f.button.width = 0; }],
    ['disabled property', f => { f.button.disabled = true; }],
    ['disabled attribute', f => { f.button.setAttribute('disabled','disabled'); }],
    ['aria-disabled attribute', f => { f.button.setAttribute('aria-disabled','true'); }],
    ['disabled class', f => { f.button.className += ' disabled'; }],
    ['is-disabled class', f => { f.button.className += ' is-disabled'; }],
    ['ForceQuit label', f => { f.label.textContent = 'Quit Game'; }],
    ['unexpected title', f => { f.title.textContent = 'Error'; }],
    ['unknown outer warning', f => { f.container.append(f.el('warning','Read this warning')); }],
    ['unknown header warning', f => { f.header.append(f.el('warning','Read this warning')); }],
    ['unexpected content container', f => { f.popup.mContentContainer={}; }],
    ['duplicate footer control', f => { f.footer.append(f.el('button-1', 'Other')); }],
    ['duplicate label node', f => { f.button.append(f.el('label','Ok','span')); }],
    ['unrecognized OK shape', f => { f.button.className = 'other'; }],
    ['disconnected button', f => { f.footer.remove(f.button); }],
    ['foreign root', f => { f.root.className = 'foreign-root'; }],
    ['empty updates', f => { f.list.remove(f.initial.row); }],
    ['mixed debug notice', f => { f.list.append(f.el('msu-mod-info-container').append(f.el('description-font-normal font-color-description','Read this error'))); }],
    ['unknown direct row', f => { f.list.append(f.el('debug-notice','Error')); }],
    ['unknown row child', f => { f.initial.row.append(f.el('debug-notice','Error')); }],
    ['missing version', f => { f.initial.row.remove(f.initial.versionRow); }],
    ['duplicate version', f => { f.initial.versionRow.append(f.el('msu-mod-version-info','0.1 => 0.2 (Update Available)')); }],
    ['unknown version content', f => { f.initial.version.textContent = 'latest'; }],
    ['nonplain name', f => { f.initial.name.append(f.el('', 'extra', 'span')); }],
    ['long name', f => { f.initial.name.textContent = 'x'.repeat(161); }],
    ['unpaired patch notes', f => { f.initial.row.childNodes.splice(3,1); }],
    ['unknown patch notes label', f => { f.initial.row.childNodes[2].textContent = 'A serious warning'; }],
    ['too many updates', f => { for (let i=0;i<20;i++) f.list.append(f.row('Example '+i).row); }],
    ['oversized complete content', f => { f.initial.row.childNodes[3].textContent = 'x'.repeat(32769); }]
]) test(name + ' refuses without an effect', () => refuses(change));
test('multiple genuine updates and collapsed notes are recognized', () => {
    const f = fixture(); f.list.append(f.row('Second Framework','1.0.0-rc.1','1.0.0',false).row); f.initial.row.childNodes[2].textContent = 'Click to show patch notes'; f.initial.row.childNodes[3].textContent = '';
    assert.equal(f.inspect().Updates.length, 2);
});
test('validation consumes once before the external native effect', () => {
    const f = fixture(), inspected = f.inspect(), args = {Snapshot:inspected.Snapshot};
    const proof = f.helper.validate(args); assert.equal(proof.Validated, true); assert.equal(f.hideCalls, 0); assert.equal(f.helper.status(args).State, 'Requested');
    f.nativeHide(); assert.equal(f.hideCalls, 1);
    assert.equal(f.helper.status(args).State, 'Requested');
    f.settle(); assert.deepEqual(JSON.parse(JSON.stringify(f.helper.status(args))), {Snapshot:args.Snapshot,Generation:3,State:'Settled'}); assert.equal(f.hideCalls, 1);
    assert.throws(() => f.helper.validate(args)); assert.equal(f.hideCalls, 1);
});
test('status cannot authorize an unconsumed snapshot', () => { const f=fixture(), result=f.inspect(); assert.throws(() => f.helper.status({Snapshot:result.Snapshot})); assert.equal(f.hideCalls,0); });
test('consumption starts a separate bounded settlement lease', () => { const f=fixture(), result=f.inspect(), args={Snapshot:result.Snapshot}; f.tick(4999); f.helper.validate(args); f.tick(4999); f.settle(); assert.equal(f.helper.status(args).State,'Settled'); f.tick(2); assert.throws(() => f.helper.status(args)); });
test('observer records carry old values only when requested', () => {
    const f=fixture(), observer=new f.context.MutationObserver(()=>{}), node=f.context.document.createElement('div');
    observer.observe(node,{attributes:true,attributeOldValue:true});node.setAttribute('data-proof','a');node.setAttribute('data-proof','b');node.removeAttribute('data-proof');
    const records=observer.takeRecords();assert.deepEqual(records.map(row=>row.oldValue),[null,'a','b']);assert.ok(records.every(row=>row.type==='attributes'&&row.target===node&&row.attributeName==='data-proof'&&row.attributeNamespace===null));
    observer.observe(node,{attributes:true});node.setAttribute('data-proof','a');node.setAttribute('data-proof','b');assert.deepEqual(observer.takeRecords().map(row=>row.oldValue),[null,null]);observer.disconnect();
});
test('pending idempotent attributes preserve the original snapshot', () => {
    const f=fixture();f.list.setAttribute('style','height: 300px;');f.listWrapper.setAttribute('id','known-list');const result=f.inspect(),args={Snapshot:result.Snapshot};
    f.list.setAttribute('style','height: 300px;');f.listWrapper.setAttribute('id','known-list');f.title.setAttribute('class',f.title.getAttribute('class'));
    assert.equal(f.helper.validate(args).Snapshot,result.Snapshot);assert.equal(f.hideCalls,0);
});
test('a proven null-old-value no-op cannot authorize a second acknowledgement', () => {
    const f=fixture(),result=f.inspect(),args={Snapshot:result.Snapshot};f.observers[0].records.push({type:'attributes',target:f.list,attributeName:'data-absent',attributeNamespace:null,oldValue:null});
    assert.equal(f.helper.validate(args).Validated,true);f.observers[0].records.push({type:'attributes',target:f.list,attributeName:'data-absent',attributeNamespace:null,oldValue:null});f.flush();assert.throws(()=>f.helper.validate(args));assert.equal(f.hideCalls,0);
});
test('delivered idempotent attributes do not invalidate or renew the lease', () => {
    const f=fixture();f.list.setAttribute('style','height: 300px;');const result=f.inspect(),args={Snapshot:result.Snapshot};
    for(let i=0;i<4;i++){f.tick(1000);f.list.setAttribute('style','height: 300px;');f.flush();}
    assert.ok(!f.helper.mLease.Changed);f.tick(1001);assert.throws(()=>f.helper.validate(args));assert.equal(f.hideCalls,0);
});
test('idempotent maintenance remains safe during read-only settlement', () => {
    const f=fixture();f.list.setAttribute('style','height: 300px;');const result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);f.nativeHide();f.settle();
    f.list.setAttribute('style','height: 300px;');f.flush();assert.equal(f.helper.status(args).State,'Settled');assert.throws(()=>f.helper.validate(args));assert.equal(f.hideCalls,1);
});
for(const [name,change] of [
    ['present attribute ABA',f=>{f.list.setAttribute('data-proof','b');f.list.setAttribute('data-proof','a');}],
    ['absent attribute ABA',f=>{f.list.setAttribute('data-other-proof','b');f.list.removeAttribute('data-other-proof');}],
    ['style attribute ABA',f=>{f.list.setAttribute('style','height: 301px;');f.list.setAttribute('style','height: 300px;');}],
    ['changed layout attribute',f=>{f.list.setAttribute('style','height: 301px;');}]
])test(name+' refuses despite any unchanged final semantic text',()=>{
    const f=fixture();f.list.setAttribute('data-proof','a');f.list.setAttribute('style','height: 300px;');const result=f.inspect();change(f);assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
});
test('attribute ABA delivered in separate callbacks remains invalidated', () => {
    const f=fixture();f.list.setAttribute('data-proof','a');const result=f.inspect();f.list.setAttribute('data-proof','b');f.flush();f.list.setAttribute('data-proof','a');f.flush();assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
});
test('no-op records cannot clear a previously delivered real change', () => {
    const f=fixture();f.list.setAttribute('data-proof','a');const result=f.inspect();f.list.setAttribute('data-proof','b');f.flush();f.list.setAttribute('data-proof','a');f.flush();f.list.setAttribute('data-proof','a');f.flush();assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
});
test('mixed no-op maintenance and content ABA refuse in either record order', () => {
    for(const noOpFirst of [true,false]){
        const f=fixture();f.list.setAttribute('data-proof','a');const result=f.inspect(),noop=()=>f.list.setAttribute('data-proof','a'),change=()=>{f.title.textContent='Other';f.title.textContent='Info Popup';};
        if(noOpFirst){noop();change();}else{change();noop();}assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
    }
});
test('malformed or unknown queued mutation records fail closed', () => {
    for(const malformed of [null,{}, {type:'unknown'}, {type:'attributes',attributeName:'data-proof'}, {type:'attributes',attributeName:'',oldValue:null}, {type:'attributes',attributeName:3,oldValue:null}, {type:'attributes',attributeName:'data-proof',oldValue:3}, {type:'attributes',attributeName:'data-proof',oldValue:null,attributeNamespace:'urn:foreign'}, {type:'attributes',attributeName:'data-proof',oldValue:null,target:null}]){
        const f=fixture(),result=f.inspect();f.observers[0].records.push(malformed===null?null:Object.assign({target:f.list,attributeNamespace:null},malformed));assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
    }
});
test('throwing attribute read invalidates the queued proof', () => {
    const f=fixture(),result=f.inspect();f.observers[0].records.push({type:'attributes',target:f.list,attributeName:'data-proof',attributeNamespace:null,oldValue:null});f.list.getAttribute=()=>{throw Error('native getter failed');};assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
});
test('malformed delivered records invalidate despite subsequent no-op delivery', () => {
    const f=fixture();f.list.setAttribute('data-proof','a');const result=f.inspect();f.observers[0].records.push({type:'attributes',target:f.list,attributeName:'data-proof',attributeNamespace:null});f.flush();f.list.setAttribute('data-proof','a');f.flush();assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
});
test('detached proof refuses observers that ignore old-value options', () => {
    const f=fixture(),Native=f.context.MutationObserver;f.context.MutationObserver=function(callback){const observer=new Native(callback),observe=observer.observe;observer.observe=function(node,options){observe.call(this,node,Object.assign({},options,{attributeOldValue:false}));};return observer;};assert.throws(()=>f.inspect());assert.equal(f.helper.mLease,null);assert.equal(f.hideCalls,0);
});
test('detached proof refuses missing old values and malformed record provenance', () => {
    for(const corrupt of [record=>{delete record.oldValue;},record=>{record.target=null;},record=>{record.type='childList';},record=>{record.attributeName='other';}]){
        const f=fixture(),Native=f.context.MutationObserver;f.context.MutationObserver=function(callback){const observer=new Native(callback),take=observer.takeRecords;observer.takeRecords=function(){const records=take.call(this);for(const record of records)corrupt(record);return records;};return observer;};assert.throws(()=>f.inspect());assert.equal(f.helper.mLease,null);assert.equal(f.hideCalls,0);
    }
});
test('second inspection read tolerates no-op records but refuses attribute ABA', () => {
    for(const aba of [false,true]){
        const f=fixture();f.list.setAttribute('data-proof','a');const read=f.helper.read;let reads=0;f.helper.read=function(status){const view=read.call(this,status);if(++reads===2){if(aba)f.list.setAttribute('data-proof','b');f.list.setAttribute('data-proof','a');}return view;};
        if(aba){assert.throws(()=>f.inspect());assert.equal(f.helper.mLease,null);}else assert.equal(f.inspect().State,'Full');assert.equal(f.hideCalls,0);
    }
});
test('validation read tolerates no-op records but refuses a read-induced ABA', () => {
    for(const aba of [false,true]){
        const f=fixture();f.list.setAttribute('data-proof','a');const result=f.inspect(),read=f.helper.read;f.helper.read=function(status){const view=read.call(this,status);if(aba)f.list.setAttribute('data-proof','b');f.list.setAttribute('data-proof','a');return view;};
        if(aba)assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));else assert.equal(f.helper.validate({Snapshot:result.Snapshot}).Validated,true);assert.equal(f.hideCalls,0);
    }
});
test('settlement read tolerates no-op records but refuses a read-induced ABA', () => {
    for(const aba of [false,true]){
        const f=fixture();f.list.setAttribute('data-proof','a');const result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);f.nativeHide();f.settle();const read=f.helper.read;f.helper.read=function(status){const view=read.call(this,status);if(aba)f.list.setAttribute('data-proof','b');f.list.setAttribute('data-proof','a');return view;};
        if(aba)assert.throws(()=>f.helper.status(args));else assert.equal(f.helper.status(args).State,'Settled');assert.throws(()=>f.helper.validate(args));assert.equal(f.hideCalls,1);
    }
});
test('complete fixed scrollbar graph is recognized without changing live content', () => {
    const f=fixture(),graph=scrollbar(f),before=f.container.innerHTML,result=f.inspect();assert.equal(result.State,'Full');assert.equal(f.container.innerHTML,before);assert.equal(f.helper.mLease.View.Layout.length,graph.layout.length);assert.equal(f.hideCalls,0);
});
test('changed styles on every captured scrollbar layout node allow only consumed settlement', () => {
    const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);
    for(const [index,node]of graph.layout.entries())node.setAttribute('style','height: '+(index+20)+'px; top: 0px;');
    assert.equal(f.helper.status(args).State,'Requested');assert.equal(f.hideCalls,0);f.nativeHide();f.settle();assert.equal(f.helper.status(args).State,'Settled');assert.throws(()=>f.helper.validate(args));assert.equal(f.hideCalls,1);
});
test('delivered scrollbar layout changes preserve consumed settlement', () => {
    const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);graph.viewport.setAttribute('style','width: 400px;');graph.nodes.aciSb_drag_v.setAttribute('style','height: 50px;');f.flush();assert.equal(f.helper.status(args).State,'Requested');f.nativeHide();f.settle();f.listWrapper.setAttribute('style','height: 0px;');f.flush();assert.equal(f.helper.status(args).State,'Settled');assert.equal(f.hideCalls,1);
});
test('gray maintenance is allowed only on the two captured consumed bars', () => {
    const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);for(const node of graph.bars)node.className+=' aciSb_gray';f.flush();assert.equal(f.helper.status(args).State,'Requested');for(const node of graph.bars)node.className=node.className.replace(' aciSb_gray','');f.nativeHide();f.settle();assert.equal(f.helper.status(args).State,'Settled');assert.equal(f.hideCalls,1);
});
test('consumed scrollbar maintenance never extends the five-second lease', () => {
    const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);for(let i=0;i<4;i++){f.tick(1000);graph.viewport.setAttribute('style','height: '+i+'px;');assert.equal(f.helper.status(args).State,'Requested');}f.tick(1001);graph.viewport.setAttribute('style','height: 50px;');assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,0);
});
test('layout and gray mutations before validation refuse instead of being forgiven later', () => {
    for(const change of [g=>g.viewport.setAttribute('style','height: 50px;'),g=>{g.vertical.className+=' aciSb_gray';}]){
        const f=fixture(),graph=scrollbar(f),result=f.inspect();change(graph);assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
    }
});
test('a latched pre-consumption layout change cannot be cleared by restoring it', () => {
    const f=fixture(),graph=scrollbar(f);graph.viewport.setAttribute('style','height: 100px;');const result=f.inspect();graph.viewport.setAttribute('style','height: 50px;');f.flush();graph.viewport.setAttribute('style','height: 100px;');f.flush();assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot}));assert.equal(f.hideCalls,0);
});
test('all notice content styles remain strict after consumption', () => {
    for(const select of [f=>f.title,f=>f.header,f=>f.initial.row,f=>f.initial.name,f=>f.list,f=>f.footer,f=>f.button,f=>f.label]){
        const f=fixture();scrollbar(f);const result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);select(f).setAttribute('style','opacity: 0.5;');assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,0);
    }
});
test('unrecognized scrollbar attributes and class changes remain strict after consumption', () => {
    for(const change of [g=>g.viewport.setAttribute('data-other','value'),g=>g.vertical.setAttribute('title','Other notice'),g=>{g.vertical.className+=' other';},g=>{g.viewport.className+=' aciSb_gray';},g=>{g.nodes.aciSb_drag_v.className+=' aciSb_gray';},g=>{g.vertical.className=g.vertical.className.replace('aciSb_bar_v','aciSb_bar_v_fake');}]){
        const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);change(graph);assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,0);
    }
});
test('forged scrollbar prefixes on content do not gain layout permission', () => {
    const f=fixture();scrollbar(f);f.initial.row.className+=' aciSb_drag_v aciSb_gray';const result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);f.initial.row.setAttribute('style','height: 0px;');assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,0);
});
test('replaced layout nodes cannot inherit captured style permission', () => {
    const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);const old=graph.nodes.aciSb_drag_vg,replacement=old.cloneNode(true);old.parentNode.remove(old);graph.nodes.aciSb_drag_v.append(replacement);replacement.setAttribute('style','height: 0px;');assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,0);
});
test('chrome child-list changes and text ABA remain strict after consumption', () => {
    for(const change of [g=>{const node=g.nodes.aciSb_drag_vg,parent=node.parentNode;parent.remove(node);parent.append(node);},g=>{g.resize.textContent='Other warning';g.resize.textContent='';},g=>{g.viewport.append(g.viewport.childNodes[0].cloneNode(true));},g=>{g.nodes.aciSb_drag_vg.append({nodeType:3,nodeValue:'Notice',parentNode:null});}]){
        const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);change(graph);assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,0);
    }
});
test('title, notes and ForceQuit label ABA remain strict after native hide', () => {
    for(const select of [f=>f.title,f=>f.initial.row.childNodes[3],f=>f.label]){
        const f=fixture();scrollbar(f);const result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);f.nativeHide();f.settle();const node=select(f),old=node.textContent;node.textContent='Other warning';node.textContent=old;f.flush();assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,1);
    }
});
test('malformed style records cannot use the consumed layout exception', () => {
    for(const corrupt of [record=>{delete record.oldValue;},record=>{record.attributeNamespace='urn:foreign';},record=>{record.type='characterData';},record=>{record.target=null;}]){
        const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);const record={type:'attributes',target:graph.viewport,attributeName:'style',attributeNamespace:null,oldValue:null};corrupt(record);f.observers[0].records.push(record);assert.throws(()=>f.helper.status(args));assert.equal(f.hideCalls,0);
    }
});
test('a consumed read may resize captured chrome while semantic attribute ABA still refuses', () => {
    for(const semantic of [false,true]){
        const f=fixture(),graph=scrollbar(f),result=f.inspect(),args={Snapshot:result.Snapshot};f.helper.validate(args);f.nativeHide();f.settle();const read=f.helper.read;f.helper.read=function(status){const view=read.call(this,status);graph.viewport.setAttribute('style','height: 0px;');if(semantic){f.initial.row.setAttribute('data-proof','changed');f.initial.row.removeAttribute('data-proof');}return view;};if(semantic)assert.throws(()=>f.helper.status(args));else assert.equal(f.helper.status(args).State,'Settled');assert.equal(f.hideCalls,1);
    }
});
test('every missing scrollbar node or extra graph edge refuses recognition', () => {
    const template=fixture(),roles=Object.keys(scrollbar(template).nodes);
    for(const role of roles){const f=fixture(),graph=scrollbar(f),node=graph.nodes[role];node.parentNode.remove(node);assert.throws(()=>f.inspect(),role);assert.equal(f.hideCalls,0);}
    for(const role of ['wrapper',...roles]){const f=fixture(),graph=scrollbar(f),node=role==='wrapper'?f.listWrapper:graph.nodes[role];node.append(f.el('aciSb_unexpected'));assert.throws(()=>f.inspect(),role);assert.equal(f.hideCalls,0);}
});
test('scrollbar edge order and required exact role tokens are verified', () => {
    const template=fixture(),graph=scrollbar(template),parents=['wrapper',...Object.keys(graph.nodes).filter(role=>graph.nodes[role].childNodes.length>1)];
    for(const role of parents){const f=fixture(),current=scrollbar(f),parent=role==='wrapper'?f.listWrapper:current.nodes[role],first=parent.childNodes[0];parent.remove(first);parent.append(first);assert.throws(()=>f.inspect(),role);assert.equal(f.hideCalls,0);}
    for(const role of Object.keys(graph.nodes)){const f=fixture(),current=scrollbar(f);current.nodes[role].className=role+'_fake';assert.throws(()=>f.inspect(),role);assert.equal(f.hideCalls,0);}
});
test('settlement projection removes only detached layout styles and bar gray tokens', () => {
    const f=fixture(),graph=scrollbar(f);graph.viewport.setAttribute('style','height: 50px;');graph.vertical.className+=' aciSb_gray';f.title.setAttribute('style','color: white;');f.initial.row.setAttribute('data-keep','content');const before=f.container.innerHTML,view=f.helper.read(false);assert.equal(f.container.innerHTML,before);assert.match(view.Content,/height: 50px/);assert.doesNotMatch(view.SettlementContent,/height: 50px/);assert.doesNotMatch(view.SettlementContent,/aciSb_gray/);assert.match(view.SettlementContent,/color: white/);assert.match(view.SettlementContent,/data-keep="content"/);assert.equal(f.hideCalls,0);
});
for (const [name, change] of [
    ['content changed', f => { f.initial.row.childNodes[3].textContent = 'New update notes'; }],
    ['title changed', f => { f.title.textContent = 'Different'; }],
    ['title changed back', f => { f.title.textContent = 'Different'; f.title.textContent = 'Info Popup'; }],
    ['content changed back', f => { const old=f.initial.row.childNodes[3].textContent; f.initial.row.childNodes[3].textContent='Other'; f.initial.row.childNodes[3].textContent=old; }],
    ['ForceQuit changed back', f => { f.label.textContent='Quit Game'; f.label.textContent='Ok'; }],
    ['same-html row replaced', f => { f.list.remove(f.initial.row); f.list.append(f.row().row); }],
    ['original row removed then reinserted', f => { f.list.remove(f.initial.row); f.list.append(f.initial.row); }],
    ['singleton replaced', f => { f.context.MSU.Popup = Object.assign({}, f.popup); f.context.Screens.MSUPopup = f.context.MSU.Popup; }],
    ['native handle replaced', f => { f.popup.mSQHandle=43; }],
    ['generation changed', f => { f.owner.mGeneration++; }],
    ['lease expired', f => { f.tick(5001); }],
    ['clock moved backward', f => { f.tick(-1); }],
    ['observer callback already fired', f => { f.initial.row.childNodes[3].textContent='New notes'; f.flush(); }]
]) test(name + ' invalidates the snapshot', () => { const f=fixture(), result=f.inspect(); change(f); assert.throws(() => f.helper.validate({Snapshot:result.Snapshot})); assert.equal(f.hideCalls,0); assert.equal(f.helper.mLease,null); });
test('explicit invalidation disconnects observation and refuses a stale ID', () => { const f=fixture(), result=f.inspect(); f.helper.invalidate(); assert.equal(f.observers[0].targets.length,0); assert.throws(() => f.helper.validate({Snapshot:result.Snapshot})); });
test('malformed observer behavior refuses inspection and clears the lease before cleanup', () => {
    for (const make of [
        () => { throw Error('construction failed'); },
        () => ({takeRecords(){return [];},disconnect(){}}),
        () => ({observe(){},takeRecords(){throw Error('records failed');},disconnect(){}}),
        () => ({observe(){throw Error('observe failed');},takeRecords(){return [];},disconnect(){throw Error('cleanup failed');}}),
        () => ({observe(){throw Error('observe failed');},takeRecords(){return [];}})
    ]) {
        const f=fixture(); f.context.MutationObserver=function(){return make();}; assert.throws(()=>f.inspect()); assert.equal(f.helper.mLease,null); assert.equal(f.hideCalls,0);
    }
});
test('throwing observer cleanup cannot leave a reusable lease', () => { const f=fixture(), result=f.inspect(); f.helper.mLease.Observer.disconnect=function(){throw Error('cleanup failed');}; assert.throws(()=>f.helper.invalidate()); assert.equal(f.helper.mLease,null); assert.throws(()=>f.helper.validate({Snapshot:result.Snapshot})); assert.equal(f.hideCalls,0); });
test('new inspection supersedes the previous snapshot', () => { const f=fixture(), old=f.inspect(), next=f.inspect(); assert.notEqual(old.Snapshot,next.Snapshot); assert.equal(f.observers[0].targets.length,0); assert.throws(() => f.helper.validate({Snapshot:old.Snapshot})); });
test('recreated helper in the same runtime cannot reuse a snapshot identity', () => { const f=fixture(), old=f.inspect(); f.helper.invalidate(); const replacement=new f.context.AgentBridgeMenuPopup({mGeneration:f.owner.mGeneration}), next=replacement.inspect({}); assert.notEqual(next.Snapshot,old.Snapshot); assert.throws(()=>replacement.validate({Snapshot:old.Snapshot})); });
test('replacement or content mutation after validation refuses settlement', () => {
    for (const mutate of [f => { f.title.textContent='Other'; }, f => { f.list.append(f.el('debug-notice','Error')); }, f => { f.context.Screens.MSUPopup={}; }, f => { f.owner.mGeneration++; }]) { const f=fixture(), result=f.inspect(), args={Snapshot:result.Snapshot}; f.helper.validate(args); f.nativeHide(); f.settle(); mutate(f); assert.throws(() => f.helper.status(args)); assert.equal(f.hideCalls,1); }
});
test('an exception after external native effect cannot grant another validation', () => { const f=fixture(), result=f.inspect(), args={Snapshot:result.Snapshot}; f.helper.validate(args); assert.throws(() => { f.nativeHide(); throw Error('transport reply lost'); }); assert.throws(() => f.helper.validate(args)); assert.equal(f.hideCalls,1); });
test('helper contains no hide, click, selector, eval or transport effect', () => { assert.doesNotMatch(source,/\.hide\s*\(|\.click\s*\(|\.trigger\s*\(|\$\s*\(|querySelector|new Function|\beval\s*\(|SQ\.call/); });
test('Bridge frontend requires the explicit capability independently of scripts', () => {
    const f=fixture(); f.context.MSUUIScreen=function(){}; f.context.registerScreen=function(){};
    vm.runInContext(fs.readFileSync('mod/ui/mods/agent_bridge/bridge.js','utf8'),f.context);
    const screen=new f.context.AgentBridgeScreen(), inspect={Action:'menu.msu_updates.inspect',Args:{}};
    assert.throws(()=>screen.frontend(inspect)); screen.mAllowMSUUpdates=false; assert.throws(()=>screen.frontend(inspect));
    screen.mAllowScripts=false; screen.mAllowMSUUpdates=true;
    const result=screen.frontend(inspect), args={Snapshot:result.Snapshot};
    assert.equal(screen.frontend({Action:'menu.msu_updates.ack',Args:args}).Validated,true);
    assert.equal(screen.frontend({Action:'menu.msu_updates.status',Args:args}).State,'Requested');
    assert.equal(f.hideCalls,0);
});
// Optional private seam: load the installed MSU source externally, never vendor it.
if (process.env.BRIDGE_TEST_MSU_POPUP_SOURCE) test('installed popup native-hide route transitions Full to Small without quit', () => {
    const context={registerScreen(){},SQ:{call(){throw Error('unexpected quit or transport');}}}; vm.createContext(context); vm.runInContext(fs.readFileSync(process.env.BRIDGE_TEST_MSU_POPUP_SOURCE,'utf8'),context);
    const popup=new context.MSUPopup(), transitions=[]; popup.mCurrentState=popup.mState.Full; popup.fadeIn=node => transitions.push(['in',node]); popup.fadeOut=node => transitions.push(['out',node]); popup.mContainer='full'; popup.mSmallContainer='small'; popup.hide(); assert.equal(popup.mCurrentState,popup.mState.Small); assert.deepEqual(transitions,[['in','small'],['out','full']]);
});
console.log('MENU POPUP PASS: '+passed+' fixed schema, stale lease, race, one-use proof and settlement cases (owned fixtures; no native acceptance)');
