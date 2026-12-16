/* ES5. Fixed MSU update-notice inspection only; native code owns the hide effect. */
var AgentBridgeMenuPopup = (function () {
    var serial = 0;
    return function (owner) {
        this.mOwner = owner;
        this.mLease = null;
        // Recreated Bridge screens can reuse a generation; the runtime serial cannot.
        this.nextSnapshot = function (generation) {
            if (serial >= 2147483647) throw Error('Popup snapshot identities exhausted');
            return 'msu-update:' + generation + ':' + (++serial);
        };
    };
})();
AgentBridgeMenuPopup.prototype.invalidate = function () {
    var lease = this.mLease;
    this.mLease = null;
    if (lease && lease.Observer) lease.Observer.disconnect();
};
AgentBridgeMenuPopup.prototype.args = function (args, snapshot) {
    if (!args || Object.prototype.toString.call(args) !== '[object Object]') throw Error('Popup arguments must be an object');
    var keys = Object.keys(args);
    if (keys.length !== (snapshot ? 1 : 0) || (snapshot && (keys[0] !== 'Snapshot' || typeof args.Snapshot !== 'string' || !/^msu-update:[0-9]+:[0-9]+$/.test(args.Snapshot) || args.Snapshot.length > 96))) throw Error('Unexpected popup arguments');
};
AgentBridgeMenuPopup.prototype.read = function (status) {
    function fail() { throw Error('Unrecognized or unsettled MSU update popup'); }
    function one(value) {
        if (!value || value.length !== 1 || !value[0] || value[0].nodeType !== 1) fail();
        var node = value[0];
        if (!document.documentElement.contains(node)) fail();
        return node;
    }
    function has(node, name) { return (' ' + node.className + ' ').indexOf(' ' + name + ' ') !== -1; }
    function children(node, allowText) {
        var found = [], i, child;
        for (i = 0; i < node.childNodes.length; i++) {
            child = node.childNodes[i];
            if (child.nodeType === 1) found.push(child);
            else if (child.nodeType !== 3 || (!allowText && /\S/.test(child.nodeValue))) fail();
        }
        return found;
    }
    function text(node, bound) {
        var value = node.textContent;
        if (typeof value !== 'string' || value.length > bound) fail();
        return value.replace(/\s+/g, ' ').replace(/^ | $/g, '');
    }
    function visible(node, settled) {
        var current = node, style, opacity, box = node.getBoundingClientRect();
        if (!(box.width > 0 && box.height > 0)) return false;
        while (current && current.nodeType === 1) {
            style = getComputedStyle(current);
            if (style.display === 'none' || style.visibility === 'hidden' || style.visibility === 'collapse') return false;
            opacity = Number(style.opacity);
            if (!isFinite(opacity) || opacity <= 0 || (settled && opacity !== 1)) return false;
            current = current.parentNode;
        }
        return true;
    }
    function disabled(node) {
        return !!node.disabled || node.getAttribute('disabled') !== null || node.getAttribute('aria-disabled') === 'true' || has(node, 'disabled') || has(node, 'is-disabled');
    }
    function readNotice() {
    if (typeof MSU === 'undefined' || typeof Screens === 'undefined' || !MSU.Popup || MSU.Popup !== Screens.MSUPopup) fail();
    var popup = MSU.Popup;
    if (popup.mID !== 'MSUPopup' || popup.mSQHandle === null || popup.mSQHandle === undefined || !popup.mState || popup.mState.Full !== 2 || popup.mState.Small !== 1 || (popup.mCurrentState !== 2 && !(status && popup.mCurrentState === 1))) fail();
    var container = one(popup.mContainer), small = one(popup.mSmallContainer), header = one(popup.mHeaderContainer), wrapper = one(popup.mListContainer), title = one(popup.mTitle), list = one(popup.mListScrollContainer), footer = one(popup.mFooterContainer), button = one(popup.mOkButton);
    if (!has(container, 'msu-popup') || !has(small, 'msu-popup-small') || container.parentNode !== small.parentNode || !has(container.parentNode, 'root-screen') || !container.contains(title) || !container.contains(list) || !container.contains(footer) || !footer.contains(button)) fail();
    var containerChildren = children(container), headerChildren = children(header);
    if (popup.mContentContainer !== null || containerChildren.length !== 3 || containerChildren[0] !== header || containerChildren[1] !== wrapper || containerChildren[2] !== footer || headerChildren.length !== 1 || headerChildren[0] !== title || !wrapper.contains(list)) fail();
    // Sizzle in the shipped jQuery temporarily changes context IDs during find().
    // Read the fixed shipped button schema directly so inspection stays read-only.
    var buttonChildren = children(button), buttonText = buttonChildren[0];
    if (buttonChildren.length !== 1) fail();
    if (!button.contains(buttonText) || !has(button, 'ok-button') || !has(button, 'button-1') || buttonText.tagName.toUpperCase() !== 'SPAN' || !has(buttonText, 'label') || text(title, 80) !== 'Info Popup' || text(buttonText, 32) !== 'Ok' || disabled(button)) fail();
    var labelChildren = children(buttonText, true);
    if (children(title, true).length || buttonChildren.length !== 1 || buttonChildren[0] !== buttonText || labelChildren.length) fail();
    // The known footer contains one normal OK control, never a second control.
    var footerChildren = children(footer);
    if (footerChildren.length !== 1 || footerChildren[0] !== button) fail();
    if (!status && (!visible(container, true) || !visible(button, true) || getComputedStyle(small).display !== 'none')) fail();
    var rows = children(list), updates = [], i, j, parts, versions, name, version, notes, description, marker, sources, part, versionParts;
    if (rows.length < 1 || rows.length > 20 || list.innerHTML.length > 32768) fail();
    for (i = 0; i < rows.length; i++) {
        if (!has(rows[i], 'msu-mod-info-container')) fail();
        parts = children(rows[i]); name = null; version = null; notes = null; description = null; marker = null;
        for (j = 0; j < parts.length; j++) {
            part = parts[j];
            if (has(part, 'msu-mod-name-row') && name === null) name = part;
            else if (has(part, 'msu-mod-version-row') && version === null) version = part;
            else if (has(part, 'msu-mod-info-description') && description === null) description = part;
            else if (has(part, 'msu-popup-is-new-symbol') && marker === null && !part.childNodes.length) marker = part;
            else if (has(part, 'description-font-normal') && has(part, 'font-color-description') && notes === null && /^(Click to hide patch notes|Click to show patch notes)$/.test(text(part, 80))) notes = part;
            else fail();
        }
        if (!name || !version || (!!notes !== !!description) || !text(name, 160)) fail();
        // Names and version metadata are plain renderer text, not arbitrary notices.
        if (children(name, true).length !== 0) fail();
        versionParts = children(version); versions = []; sources = 0;
        for (j = 0; j < versionParts.length; j++) {
            part = versionParts[j];
            if (has(part, 'msu-mod-version-info')) versions.push(part);
            else if (has(part, 'l-source-button') && ++sources <= 8) { /* Never activate source links. */ }
            else fail();
        }
        if (versions.length !== 1) fail();
        version = text(versions[0], 180);
        if (!/^[0-9][0-9A-Za-z.+_-]* => [0-9][0-9A-Za-z.+_-]* \(Update Available\)$/.test(version)) fail();
        var spans = children(versions[0], true);
        if (spans.length !== 1 || spans[0].tagName.toUpperCase() !== 'SPAN' || children(spans[0], true).length !== 0) fail();
        updates.push({Name:text(name, 160),Version:version});
    }
    return {popup:popup,container:container,small:small,header:header,wrapper:wrapper,title:title,list:list,footer:footer,button:button,buttonText:buttonText,updates:updates};
    }
    var notice = readNotice();
    var popup = notice.popup, container = notice.container, small = notice.small, header = notice.header, wrapper = notice.wrapper, title = notice.title, list = notice.list, footer = notice.footer, button = notice.button, buttonText = notice.buttonText, updates = notice.updates;
    var nodes = [container, small, header, wrapper, title, list, footer, button, buttonText], descendants = container.getElementsByTagName('*');
    if (descendants.length > 1024) fail();
    var i;
    for (i = 0; i < descendants.length; i++) nodes.push(descendants[i]);
    if (container.innerHTML.length > 49152) fail();
    function readScrollbar(wrapper, list) {
    var layout = [], gray = [], roles = [], i;
    function layoutNode(node, role, childRoles) {
        if (node.tagName.toUpperCase() !== 'DIV' || !has(node, role)) fail();
        layout.push(node); roles.push(role);
        var actual = children(node), n;
        if (actual.length !== childRoles.length) fail();
        for (n = 0; n < childRoles.length; n++) if (!has(actual[n], childRoles[n])) fail();
        return actual;
    }
    // Recognize the complete fixed scrollbar graph, never a class-prefix or
    // whole-subtree exemption. Only these captured layout nodes may resize
    // after consumption; no styles in the notice rows/header/footer are exempt.
    if (has(wrapper, 'aciScrollBar')) {
        var chrome = children(wrapper), bar, track, drag;
        if (chrome.length !== 4 || children(chrome[0]).length !== 1 || children(chrome[0])[0] !== list) fail();
        layout.push(wrapper); roles.push('list-wrapper');
        layoutNode(chrome[0], 'aciSb_cnt', ['scroll-container']);
        for (i = 0; i < 2; i++) {
            var vertical = i === 0;
            bar = layoutNode(chrome[1+i], vertical ? 'aciSb_bar_v' : 'aciSb_bar_h', vertical ? ['aciSb_arrow_t','aciSb_space_t','aciSb_track_v','aciSb_space_b','aciSb_arrow_b'] : ['aciSb_arrow_l','aciSb_space_l','aciSb_track_h','aciSb_space_r','aciSb_arrow_r']);
            gray.push(chrome[1+i]);
            layoutNode(bar[0], vertical ? 'aciSb_arrow_t' : 'aciSb_arrow_l', []);
            layoutNode(bar[1], vertical ? 'aciSb_space_t' : 'aciSb_space_l', []);
            track = layoutNode(bar[2], vertical ? 'aciSb_track_v' : 'aciSb_track_h', vertical ? ['aciSb_track_t','aciSb_drag_vc','aciSb_track_b'] : ['aciSb_track_l','aciSb_drag_hc','aciSb_track_r']);
            layoutNode(track[0], vertical ? 'aciSb_track_t' : 'aciSb_track_l', []);
            drag = layoutNode(track[1], vertical ? 'aciSb_drag_vc' : 'aciSb_drag_hc', vertical ? ['aciSb_drag_t','aciSb_drag_v','aciSb_drag_b'] : ['aciSb_drag_l','aciSb_drag_h','aciSb_drag_r']);
            layoutNode(drag[0], vertical ? 'aciSb_drag_t' : 'aciSb_drag_l', []);
            var grip = layoutNode(drag[1], vertical ? 'aciSb_drag_v' : 'aciSb_drag_h', vertical ? ['aciSb_drag_vg'] : ['aciSb_drag_hg']);
            layoutNode(grip[0], vertical ? 'aciSb_drag_vg' : 'aciSb_drag_hg', []);
            layoutNode(drag[2], vertical ? 'aciSb_drag_b' : 'aciSb_drag_r', []);
            layoutNode(track[2], vertical ? 'aciSb_track_b' : 'aciSb_track_r', []);
            layoutNode(bar[3], vertical ? 'aciSb_space_b' : 'aciSb_space_r', []);
            layoutNode(bar[4], vertical ? 'aciSb_arrow_b' : 'aciSb_arrow_r', []);
        }
        layoutNode(chrome[3], 'aciSb_resize', []);
    }
    return {layout:layout,gray:gray,roles:roles};
    }
    var graph = readScrollbar(wrapper, list);
    var layout = graph.layout, gray = graph.gray, roles = graph.roles;
    var detached = container.cloneNode(true), copies = detached.getElementsByTagName('*');
    if (copies.length !== descendants.length) fail();
    for (i = 0; i < descendants.length; i++) {
        if (layout.indexOf(descendants[i]) !== -1) copies[i].removeAttribute('style');
        if (gray.indexOf(descendants[i]) !== -1) copies[i].className = this.withoutGray(copies[i].className);
    }
    return {Popup:popup,Handle:popup.mSQHandle,Nodes:nodes,Content:container.innerHTML,SettlementContent:detached.innerHTML,Layout:layout,LayoutRoles:roles,Gray:gray,Updates:updates,State:popup.mCurrentState,Settled:popup.mCurrentState === 1 && getComputedStyle(container).display === 'none' && visible(small, true),Watch:[header,wrapper,footer]};
};
AgentBridgeMenuPopup.prototype.withoutGray = function (value) {
    return value.replace(/(^|\s)aciSb_gray(?=\s|$)/g, ' ').replace(/\s+/g, ' ').replace(/^ | $/g, '');
};
AgentBridgeMenuPopup.prototype.same = function (left, right, consumed) {
    if (left.Popup !== right.Popup || left.Handle !== right.Handle || (consumed ? left.SettlementContent !== right.SettlementContent : left.Content !== right.Content) || left.Nodes.length !== right.Nodes.length) return false;
    for (var i = 0; i < left.Nodes.length; i++) if (left.Nodes[i] !== right.Nodes[i]) return false;
    return true;
};
AgentBridgeMenuPopup.prototype.observerProof = function () {
    // Older Coherent may report a constructible observer as a host object.
    // Prove old-value delivery before relying on it to distinguish no-op writes
    // from changed-and-restored attributes. All probe nodes remain detached.
    var node = document.createElement('div'), observer, records, name = 'data-agent-bridge-observer-proof', i;
    try {
        observer = new MutationObserver(function () {});
        observer.observe(node, {attributes:true,attributeOldValue:true});
        node.setAttribute(name, 'a');
        node.setAttribute(name, 'b');
        node.removeAttribute(name);
        records = observer.takeRecords();
        if (!records || records.length !== 3) throw Error('Popup observer old values unavailable');
        for (i = 0; i < records.length; i++) {
            if (records[i].type !== 'attributes' || records[i].target !== node || records[i].attributeName !== name || records[i].attributeNamespace != null || records[i].oldValue !== [null,'a','b'][i]) throw Error('Popup observer old values unavailable');
        }
    } finally { if (observer) observer.disconnect(); }
};
AgentBridgeMenuPopup.prototype.mutationReason = function (lease, records) {
    // A style setter can enqueue a mutation even when its serialized value is
    // unchanged. A->B->A still contains an old B record and must invalidate.
    if (!records || typeof records.length !== 'number' || records.length < 0 || records.length > 4096 || records.length % 1 !== 0) return 'invalid mutation records';
    var i, j, record, observed;
    try {
        for (i = 0; i < records.length; i++) {
            record = records[i]; observed = false;
            if (!record || record.type !== 'attributes' || !record.target || record.target.nodeType !== 1 || typeof record.attributeName !== 'string' || !/^[-A-Za-z0-9_:]{1,80}$/.test(record.attributeName) || record.attributeNamespace != null || (record.oldValue !== null && typeof record.oldValue !== 'string')) return 'content or invalid mutation';
            for (j = 0; j < lease.View.Watch.length; j++) if (lease.View.Watch[j] === record.target || lease.View.Watch[j].contains(record.target)) observed = true;
            var current = record.target.getAttribute(record.attributeName), role = lease.View.Layout.indexOf(record.target);
            if (!observed) return 'mutation outside notice';
            if (lease.Consumed && record.attributeName === 'style' && role !== -1) continue;
            if (lease.Consumed && record.attributeName === 'class' && lease.View.Gray.indexOf(record.target) !== -1 && typeof record.oldValue === 'string' && typeof current === 'string' && this.withoutGray(record.oldValue) === this.withoutGray(current)) continue;
            if (record.oldValue !== current) return 'changed attribute ' + record.attributeName + ' on ' + (role === -1 ? 'notice content' : lease.View.LayoutRoles[role]);
            lease.NoopAttributeWrites++;
        }
    } catch (error) { return 'unreadable mutation'; }
    return null;
};
AgentBridgeMenuPopup.prototype.inspect = function (args) {
    this.args(args, false);
    this.invalidate();
    // Coherent exposes this constructible host value as an object, not a function.
    if ((typeof MutationObserver !== 'function' && (typeof MutationObserver !== 'object' || MutationObserver === null)) || !this.mOwner || typeof this.mOwner.mGeneration !== 'number' || this.mOwner.mGeneration < 0 || this.mOwner.mGeneration > 2147483647 || this.mOwner.mGeneration % 1 !== 0) throw Error('Popup observation unavailable');
    var view = this.read(false), lease = {Snapshot:this.nextSnapshot(this.mOwner.mGeneration),Generation:this.mOwner.mGeneration,View:view,Time:Date.now(),Consumed:false,Changed:null,NoopAttributeWrites:0}, self = this, finalView, reason, i;
    lease.Observer = new MutationObserver(function (records) {
        var changed = self.mutationReason(lease, records);
        if (changed && !lease.Changed) lease.Changed = changed;
    });
    this.mLease = lease;
    try {
        this.observerProof();
        for (i = 0; i < view.Watch.length; i++) lease.Observer.observe(view.Watch[i], {attributes:true,attributeOldValue:true,childList:true,characterData:true,subtree:true});
        finalView = this.read(false);
        reason = lease.Changed || this.mutationReason(lease, lease.Observer.takeRecords());
        if (!this.same(view, finalView) || reason) throw Error('Popup changed during observation');
        return {Snapshot:lease.Snapshot,Generation:lease.Generation,Title:'Info Popup',Updates:view.Updates,State:'Full'};
    } catch (error) { this.invalidate(); throw error; }
};
AgentBridgeMenuPopup.prototype.check = function (args, consumed) {
    this.args(args, true);
    var lease = this.mLease, now = Date.now(), view, reason;
    try {
        if (!lease || args.Snapshot !== lease.Snapshot || lease.Consumed !== consumed) throw Error('Stale or consumed popup snapshot: identity');
        if (this.mOwner.mGeneration !== lease.Generation) throw Error('Stale or consumed popup snapshot: generation');
        if (now < lease.Time || now - lease.Time > 5000) throw Error('Stale or consumed popup snapshot: clock');
        reason = lease.Changed || this.mutationReason(lease, lease.Observer.takeRecords());
        if (reason) throw Error('Stale or consumed popup snapshot: ' + reason);
        view = this.read(consumed);
        reason = lease.Changed || this.mutationReason(lease, lease.Observer.takeRecords());
        if (reason) throw Error('Stale or consumed popup snapshot: ' + reason);
        if (!this.same(lease.View, view, consumed)) throw Error('Popup identity or content changed');
        return {Lease:lease,View:view};
    } catch (error) { this.invalidate(); throw error; }
};
AgentBridgeMenuPopup.prototype.validate = function (args) {
    var checked = this.check(args, false);
    // Consume before returning authorization. The helper never invokes hide or a click.
    checked.Lease.Consumed = true;
    checked.Lease.Time = Date.now();
    return {Snapshot:checked.Lease.Snapshot,Generation:checked.Lease.Generation,Validated:true};
};
AgentBridgeMenuPopup.prototype.status = function (args) {
    var checked = this.check(args, true);
    return {Snapshot:checked.Lease.Snapshot,Generation:checked.Lease.Generation,State:checked.View.Settled ? 'Settled' : 'Requested'};
};
