// Fixed, opt-in acknowledgement of a recognized MSU update notice. No menu input API.
::AgentBridge.MenuPopup <- {
    Popup=null,Revision=0,Lease=null,
    function enabled(){
        local b=::AgentBridge;
        return b.has(b.Config,"AllowMSUUpdates") && typeof b.Config.AllowMSUUpdates=="bool" && b.Config.AllowMSUUpdates;
    },
    function watch(popup){
        if(this.Popup==popup)return;
        local originals={};
        foreach(name in ["addMessage","setState","setInfoText","setTitle","setForceQuit","clear","connect"]){
            if(!::AgentBridge.method(popup,name))throw "Unsupported native MSU popup methods";
            originals[name] <- popup[name];
        }
        this.Revision++;this.Lease=null;
        // Native content/state changes invalidate a frontend observation even
        // when their queued Coherent update has not been painted yet.
        foreach(name,original in originals){
            local monitor=this,saved=original;
            // New slot shadows delegated methods on this singleton only.
            popup[name] <- function(...){monitor.Revision++;local arguments=[this];arguments.extend(vargv);return saved.acall(arguments);};
        }
        this.Popup=popup;
    },
    function guard(visible=true,settling=false){
        local b=::AgentBridge,w=b.State;
        if(!this.enabled())throw "MSU update acknowledgement capability disabled";
        if(b.Screen==null || b.Screen.m.JSHandle==null)throw "Connected Bridge screen required";
        if(b.Mode!="menu" || w==null || ::MSU.Serialization.IsLoading || w.isInLoadingScreen()
            || w.m.MenuStack.hasBacksteps() || !w.m.MainMenuScreen.isMainMenuVisible()
            || w.m.MainMenuScreen.isAnimating() || w.m.MainMenuScreen.m.JSHandle==null
            || ::MSU.SettingsScreen.isVisible() || ::MSU.SettingsScreen.isAnimating())throw "Settled native main menu required";
        local popup=::MSU.Popup;
        if(popup==null || popup.m.JSHandle==null || popup.isForceQuitting())throw "Normal connected MSU popup required";
        if(visible && !popup.isVisible())throw "Visible MSU popup required";
        if(!settling && popup.isAnimating())throw "MSU popup is animating";
        this.watch(popup);
        return {State=w,Bridge=b.Screen,BridgeHandle=b.Screen.m.JSHandle,Popup=popup,Handle=popup.m.JSHandle,Hide=popup.hide,Epoch=b.Epoch,Revision=this.Revision};
    },
    function same(proof,current){
        if(proof.State!=current.State || proof.Bridge!=current.Bridge || proof.BridgeHandle!=current.BridgeHandle
            || proof.Popup!=current.Popup || proof.Handle!=current.Handle || proof.Hide!=current.Hide
            || proof.Epoch!=current.Epoch || proof.Revision!=current.Revision)throw "MSU popup/native context changed";
    },
    function args(args,snapshot=false){
        if(typeof args!="table" || args.len()!=(snapshot ? 1:0))throw "Unexpected MSU update arguments";
        if(snapshot && (!("Snapshot" in args) || typeof args.Snapshot!="string" || args.Snapshot.len()<1 || args.Snapshot.len()>128))throw "Expected an opaque MSU update snapshot";
    },
    function lease(snapshot,consumed){
        local lease=this.Lease,now=::Time.getRealTimeF();
        if(lease==null || lease.Snapshot!=snapshot || lease.Consumed!=consumed || now<lease.Since || now>lease.Until)throw "Stale or consumed MSU update snapshot";
        return lease;
    },
    function begin(request){
        local action=request.Action;
        this.args(request.Args,action!="menu.msu_updates.inspect");
        local proof=this.guard(action!="menu.msu_updates.status",action=="menu.msu_updates.status");
        if(action=="menu.msu_updates.inspect"){this.Lease=null;return proof;}
        local lease=this.lease(request.Args.Snapshot,action=="menu.msu_updates.status");
        this.same(lease.Proof,proof);
        if(action=="menu.msu_updates.ack"){
            // Retire before asynchronous validation/effects. A lost callback
            // leaves an unknown outcome and must never issue another hide.
            local now=::Time.getRealTimeF();lease.Consumed=true;lease.Since=now;lease.Until=now+5.0;
        }
        return proof;
    },
    function finish(request,proof,success,result){
        if(!success){this.Lease=null;return null;}
        local action=request.Action,current=this.guard(action!="menu.msu_updates.status",action=="menu.msu_updates.status");
        this.same(proof,current);
        if(typeof result!="table")throw "Malformed MSU update frontend observation";
        if(action=="menu.msu_updates.inspect"){
            if(result.len()!=5 || !("Snapshot" in result) || typeof result.Snapshot!="string" || result.Snapshot.len()<1 || result.Snapshot.len()>128
                || !("State" in result) || result.State!="Full" || !("Generation" in result) || typeof result.Generation!="integer"
                || !("Title" in result) || typeof result.Title!="string" || result.Title!="Info Popup"
                || !("Updates" in result) || typeof result.Updates!="array" || result.Updates.len()<1 || result.Updates.len()>100)throw "Unrecognized MSU update frontend schema";
            foreach(row in result.Updates){
                if(typeof row!="table" || row.len()!=2 || !("Name" in row) || !("Version" in row)
                    || typeof row.Name!="string" || row.Name.len()<1 || row.Name.len()>256
                    || typeof row.Version!="string" || row.Version.len()<1 || row.Version.len()>128)throw "Malformed MSU update row";
            }
            local now=::Time.getRealTimeF();
            this.Lease={Snapshot=result.Snapshot,Generation=result.Generation,Proof=proof,Consumed=false,Since=now,Until=now+5.0};
            return result;
        }
        local lease=this.lease(request.Args.Snapshot,true);
        this.same(lease.Proof,current);
        if(action=="menu.msu_updates.ack"){
            if(result.len()!=3 || !("Snapshot" in result) || result.Snapshot!=lease.Snapshot
                || !("Validated" in result) || result.Validated!=true || typeof result.Validated!="bool"
                || !("Generation" in result) || result.Generation!=lease.Generation)throw "Stale MSU update frontend proof";
            // This is the normal non-forcequit native Escape route, with fresh
            // guards on this game-thread turn. Never invoke quitGame/OK input.
            current.Popup.hide();
            return {Requested=true,Snapshot=lease.Snapshot};
        }
        if(result.len()!=3 || !("Snapshot" in result) || result.Snapshot!=lease.Snapshot
            || !("State" in result) || ["Requested","Settled"].find(result.State)==null
            || !("Generation" in result) || result.Generation!=lease.Generation)throw "Malformed MSU update settlement";
        local settled=result.State=="Settled" && !current.Popup.isVisible() && !current.Popup.isAnimating();
        return {Requested=true,Settled=settled,Snapshot=lease.Snapshot};
    }
};
foreach(name in ["menu.msu_updates.inspect","menu.msu_updates.ack","menu.msu_updates.status"])
    ::AgentBridge.register(name,function(args){throw "Fixed MSU frontend handshake required";},"menu");
