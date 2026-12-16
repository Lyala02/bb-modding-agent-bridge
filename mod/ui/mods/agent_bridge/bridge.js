/* ES5, independent MSU screen. Never generates desktop mouse/keyboard input. */
var AgentBridgeScreen = function () { MSUUIScreen.call(this); this.mID = 'AgentBridgeScreen'; this.mGeneration = 0; };
AgentBridgeScreen.prototype = Object.create(MSUUIScreen.prototype);
AgentBridgeScreen.prototype.constructor = AgentBridgeScreen;
AgentBridgeScreen.prototype.createDIV = function (parent) {
    this.mContainer = $('<div class="agent-bridge-host" style="display:none"></div>').appendTo(parent);
    var owner = this;
    SQ.call(this.mSQHandle, 'onBridgeConfig', null, function (config) { owner.begin(config); });
};
AgentBridgeScreen.prototype.destroyDIV = function () { if (this.mMenuPopup) this.mMenuPopup.invalidate();this.mGeneration++; this.mContainer.remove(); this.mContainer = null; };
// Validate before Coherent's SQ marshaller sees the result. Native validation
// is too late for functions, cycles, undefined members and opaque UI objects.
AgentBridgeScreen.prototype.plainResult = function (value) {
    var nodes=0, bytes=0, ancestors=[];
    function utf8(text) {
        var size=0, i, c, next;
        for(i=0;i<text.length;i++) {
            c=text.charCodeAt(i);
            if(c<128)size++; else if(c<2048)size+=2;
            else if(c>=0xD800 && c<=0xDBFF) {
                next=text.charCodeAt(++i);
                if(!(next>=0xDC00 && next<=0xDFFF))throw Error('Invalid UTF-16 result');
                size+=4;
            } else if(c>=0xDC00 && c<=0xDFFF)throw Error('Invalid UTF-16 result');
            else size+=3;
        }
        return size;
    }
    function consume(text) { bytes+=utf8(text);if(bytes>524288)throw Error('Frontend result byte bound exceeded'); }
    function visit(v,depth) {
        if(depth>12 || ++nodes>8192)throw Error('Plain-data bound exceeded');
        if(v===null) { consume('null');return null; }
        var type=typeof v, result, i, key, tag;
        if(type==='boolean') { consume(String(v));return v; }
        if(type==='number') {
            if(!isFinite(v) || v>1e30 || v< -1e30)throw Error('Unsupported numeric result');
            consume(JSON.stringify(v));return v;
        }
        if(type==='string') {
            if(utf8(v)>131072)throw Error('String result bound exceeded');
            consume(JSON.stringify(v));return v;
        }
        tag=Object.prototype.toString.call(v);
        if(type!=='object' || (tag!=='[object Array]' && tag!=='[object Object]'))throw Error('Results must contain detached plain data');
        if(ancestors.indexOf(v)!==-1)throw Error('Cyclic frontend result');
        ancestors.push(v);consume(tag==='[object Array]' ? '[]':'{}');
        if(tag==='[object Array]') {
            result=[];
            for(i=0;i<v.length;i++) { if(i)consume(',');result.push(visit(v[i],depth+1)); }
        } else {
            result={};i=0;
            for(key in v)if(Object.prototype.hasOwnProperty.call(v,key)) {
                if(i++)consume(',');consume(JSON.stringify(key)+':');
                Object.defineProperty(result,key,{value:visit(v[key],depth+1),enumerable:true,writable:true,configurable:true});
            }
        }
        ancestors.pop();return result;
    }
    return visit(value===undefined ? null:value,0);
};
AgentBridgeScreen.prototype.frontend = function (command) {
    var a = command.Args, nodes, node;
    if (command.Action === 'menu.msu_updates.inspect' || command.Action === 'menu.msu_updates.ack' || command.Action === 'menu.msu_updates.status') {
        if (!this.mAllowMSUUpdates) throw Error('MSU update acknowledgement capability disabled');
        if (!this.mMenuPopup) this.mMenuPopup = new AgentBridgeMenuPopup(this);
        if (command.Action === 'menu.msu_updates.inspect') return this.mMenuPopup.inspect(a);
        if (command.Action === 'menu.msu_updates.ack') return this.mMenuPopup.validate(a);
        return this.mMenuPopup.status(a);
    }
    function find(selector) { var found = $(selector); if (found.length !== 1) throw Error('Selector must identify exactly one control'); return found; }
    function box(element) { var r = element.getBoundingClientRect(); return {X:r.left,Y:r.top,W:r.width,H:r.height,Right:r.right,Bottom:r.bottom}; }
    function disabled(node) { var control=$(node); return !!node.disabled || control.attr('disabled') !== undefined || control.attr('aria-disabled') === 'true' || control.hasClass('is-disabled') || control.hasClass('disabled'); }
    if (command.Action === 'ui.inspect') {
        nodes = $(a.Selector || 'button'); if (nodes.length > 300) throw Error('Selector exceeds 300-element bound');
        return nodes.map(function () { var s = getComputedStyle(this); return {Text:$(this).text().slice(0,2048),Box:box(this),Visible:$(this).is(':visible'),Disabled:disabled(this),ScrollHeight:this.scrollHeight,ClientHeight:this.clientHeight,Overflow:s.overflow,Font:s.fontSize}; }).get();
    }
    if (command.Action === 'ui.click') {
        nodes = find(a.Selector); node = nodes[0];
        if (!nodes.is(':visible') || disabled(node)) throw Error('Control hidden or disabled');
        node.scrollIntoView(false); nodes.trigger('click'); return {Dispatched:true,Selector:a.Selector};
    }
    if (command.Action === 'ui.focus') { node = find(a.Selector)[0]; node.scrollIntoView(false); node.focus(); return {Focused:document.activeElement === node}; }
    if (command.Action === 'ui.scroll') { node = find(a.Selector)[0]; node.scrollTop = a.Top; return {Top:node.scrollTop}; }
    if (command.Action === 'ui.key') { nodes = find(a.Selector); nodes.trigger($.Event('keydown',{which:a.Code,keyCode:a.Code,key:a.Key})); return {Dispatched:true}; }
    if (command.Action === 'dev.js') { return (new Function('args',a.Code)).call(window,a); }
    throw Error('Unknown frontend action');
};
AgentBridgeScreen.prototype.begin = function (config) {
    if (this.mMenuPopup) this.mMenuPopup.invalidate();
    this.mAllowMSUUpdates = config.AllowMSUUpdates === true;
    var owner = this, generation = ++this.mGeneration, busy = false, statusBusy = false;
    var base = 'http://127.0.0.1:' + config.Port, credential = '?token=' + encodeURIComponent(config.Token);
    function post(path, value, done) { $.ajax({url:base+path+credential,type:'POST',timeout:5000,contentType:'application/json',data:JSON.stringify(value),complete:done}); }
    function publish(command, response) {
        if (!response.Frontend) { post('/result',response,function () { busy=false; }); return; }
        var ok = true, result = null, error = null;
        try { result = owner.plainResult(owner.frontend(command)); }
        catch (e) {
            ok=false;result=null;error='Frontend action failed';
            // Error values need the same protection: a throwing message getter
            // or malformed UTF-16 must not strand the native callback either.
            try { error=owner.plainResult(String(e && e.message || e).slice(0,512)) || error; } catch (ignored) {}
        }
        SQ.call(owner.mSQHandle,'onBridgeFrontend',{Request:command,Success:ok,Result:result,Error:error},function (finalResponse) { post('/result',finalResponse,function () { busy=false; }); });
    }
    function tick() {
        if (generation !== owner.mGeneration || owner.mSQHandle === null) return;
        if (!statusBusy) {
            statusBusy=true;
            SQ.call(owner.mSQHandle,'onBridgeStatus',null,function (context) {
                if (generation !== owner.mGeneration) { statusBusy=false; return; }
                post('/heartbeat',context,function () { statusBusy=false; });
            });
        }
        if (!busy) {
            busy=true;
            $.ajax({url:base+'/poll'+credential,dataType:'json',timeout:5000,cache:false,success:function (command) {
                if (!command || generation !== owner.mGeneration) { busy=false; return; }
                command.Token=config.Token;
                SQ.call(owner.mSQHandle,'onBridgeCommand',command,function (response) { publish(command,response); });
            },error:function () { busy=false; }});
        }
        setTimeout(tick,250);
    }
    tick();
};
registerScreen('AgentBridgeScreen', new AgentBridgeScreen());
