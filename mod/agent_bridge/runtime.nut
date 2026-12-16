::AgentBridge <- {
    APIVersion=1,Version="0.2.1",Config=::AgentBridgeConfig,
    Epoch=0,Mode="menu",State=null,Screen=null,LastID=0,Cache={},CacheOrder=[],Actions={},
    Jobs=[],Index=0,Checks=0,Receipts=[],Errors=[],Next=0.0,Stopped=false,Started=::Time.getRealTimeF(),
    WorldStep=null,TacticalStep=null,IsolateEvents=false,AllowEvent=false,IsolateAI=false,SuppressAutosaves=false,QuitAt=null,
    function has(value,key){try{local member=value[key];return true;}catch(e){return false;}},
    function method(value,key){try{return typeof value[key]=="function";}catch(e){return false;}},
    function fields(value){
        local chain=[],result={};
        for(local current=value;current!=null;current=current.getdelegate()){
            if(chain.len()>=16)throw "Unsupported delegate depth";
            chain.insert(0,current);
        }
        foreach(level in chain)foreach(k,v in level)result[k] <- v;
        return result;
    },
    function plain(value,depth=0,budget=null){
        if(budget==null)budget={Nodes=0};
        if(depth>12 || ++budget.Nodes>8192)throw "Plain-data bound exceeded";
        local t=typeof value;
        if(t=="null" || t=="integer" || t=="bool")return value;
        if(t=="float"){if(value!=value || value>1.0e30 || value< -1.0e30)throw "Unsupported numeric result";return value;}
        if(t=="string"){if(value.len()>131072)throw "String result bound exceeded";return value;}
        if(t=="array"){local result=[];foreach(v in value)result.push(this.plain(v,depth+1,budget));return result;}
        if(t=="table"){local result={};foreach(k,v in value){if(typeof k!="string")throw "Result keys must be strings";result[k] <- this.plain(v,depth+1,budget);}return result;}
        throw "Results must contain detached plain data";
    },
    function allowedCompany(name){return this.has(this.Config,"Companies") ? this.Config.Companies.find(name)!=null:name==this.Config.Company;},
    function owned(){try{return this.allowedCompany(::World.Assets.getName());}catch(e){return false;}},
    function ready(){
        if(this.Mode!="world" || this.State==null || !this.owned())return false;
        local w=this.State;
        return !::MSU.Serialization.IsLoading && !w.isInLoadingScreen() && !w.isInputLocked()
            && w.m.CombatProperties==null && !w.m.MenuStack.hasBacksteps()
            && !w.m.EventScreen.isVisible() && !w.m.EventScreen.isAnimating();
    },
    function context(){
        local c={Protocol=1,Version=this.Version,Session=this.Config.Session,Epoch=this.Epoch,Mode=this.Mode,
            Company="",Owned=this.owned(),Ready=false,Day=null,Jobs=this.Jobs.len(),Index=this.Index,
            Checks=this.Checks,Receipts=this.Receipts.len(),Stopped=this.Stopped,Errors=this.Errors.len(),
            SettingsVisible=false,SettingsAnimating=false,EventID="",EventVisible=false,EventAnimating=false,Ironman=false,NativeSave=null,
            AllowMSUUpdates=this.has(this.Config,"AllowMSUUpdates") && typeof this.Config.AllowMSUUpdates=="bool" && this.Config.AllowMSUUpdates};
        try{c.Company=::World.Assets.getName();if(c.Owned)c.Day=::World.getTime().Days;}catch(e){}
        if(c.Owned)try{c.Ironman=::World.Assets.isIronman();if(c.Ironman)c.NativeSave=c.Company+"_"+::World.Assets.getCampaignID();}catch(e){}
        try{c.SettingsVisible=::MSU.SettingsScreen.isVisible();c.SettingsAnimating=::MSU.SettingsScreen.isAnimating();}catch(e){}
        if(this.Mode=="world" && c.Owned)try{
            local event=::World.Events.m.ActiveEvent;if(event!=null)c.EventID=event.getID();
            c.EventVisible=this.State.m.EventScreen.isVisible();c.EventAnimating=this.State.m.EventScreen.isAnimating();
        }catch(e){}
        c.Ready=this.ready();return c;
    },
    function register(name,fn,scope="world"){
        if(typeof name!="string" || name.len()==0 || name in this.Actions || typeof fn!="function")throw "Invalid or duplicate action";
        if(["any","menu","world","owned"].find(scope)==null)throw "Unknown action scope";
        this.Actions[name] <- {Fn=fn,Scope=scope};
    },
    function response(request,success,result=null,error=null){
        return {Protocol=1,Session=this.Config.Session,ID=(this.has(request,"ID") ? request.ID:0),RequestHash=(this.has(request,"RequestHash") ? request.RequestHash:""),
            Epoch=this.Epoch,Success=success,Result=result,Error=error,Context=this.context()};
    },
    function authorize(request){
        if(typeof request!="table" || request.Protocol!=1 || request.Session!=this.Config.Session
            || request.Token!=this.Config.Token || typeof request.ID!="integer" || request.ID<1
            || typeof request.RequestHash!="string" || request.RequestHash.len()!=64)throw "Invalid session/request";
        if(request.Epoch!=this.Epoch)throw "Stale epoch; inspect current context before issuing a new command";
        if(this.Mode!="menu" && !this.owned())throw "Foreign campaign: no bridge action permitted";
    },
    function remember(id,result){
        local key=id.tostring();if(!(key in this.Cache))this.CacheOrder.push(key);
        this.Cache[key] <- result;
        while(this.CacheOrder.len()>128){local old=this.CacheOrder.remove(0);delete this.Cache[old];}
        return result;
    },
    function reserveCommand(request){
        this.authorize(request);local key=request.ID.tostring();
        if(key in this.Cache){local old=this.Cache[key];
            if(old.RequestHash!=request.RequestHash)throw "Identity reused with different payload";
            if(this.has(old,"Pending"))throw "Frontend outcome pending; do not replay";
            return old;
        }
        if(request.ID<=this.LastID)throw "Retired request identity";
        this.LastID=request.ID;
        // Reserve before a possible irreversible effect, including failed effects.
        this.remember(request.ID,{Pending=true,RequestHash=request.RequestHash});
        return null;
    },
    function shortCircuitFrontend(request){
        local key=request.ID.tostring();
        if(request.Action=="menu.msu_updates.inspect" || request.Action=="menu.msu_updates.ack" || request.Action=="menu.msu_updates.status"){
            this.Cache[key].MenuPopup <- this.MenuPopup.begin(request);
            local reply=this.response(request,true,{Frontend=true});reply.Frontend <- true;return reply;
        }
        if(request.Action.slice(0,3)=="ui." || request.Action=="dev.js"){
            if((this.Mode!="world" && this.Mode!="tactical") || !this.owned())throw "Frontend actions require the owned campaign";
            if(request.Action=="dev.js" && !this.Config.AllowScripts)throw "Developer scripts disabled";
            local reply=this.response(request,true,{Frontend=true});reply.Frontend <- true;return reply;
        }
        return null;
    },
    function callAction(request){
        if(!(request.Action in this.Actions))throw "Unknown action";
        local action=this.Actions[request.Action];
        if(action.Scope=="menu" && this.Mode!="menu")throw "Main menu required";
        if(action.Scope=="world" && !this.ready())throw "Owned idle world required";
        if(action.Scope=="owned" && !this.owned())throw "Owned campaign required";
        local result=this.plain(action.Fn(request.Args));
        return this.remember(request.ID,this.response(request,true,result));
    },
    function command(request){
        local reserved=false;
        try{
            local cached=this.reserveCommand(request);
            if(cached!=null)return cached;
            reserved=true;
            local frontend=this.shortCircuitFrontend(request);
            if(frontend!=null)return frontend;
            return this.callAction(request);
        }catch(error){
            local reply=this.response(request,false,null,error.tostring());
            // Do not overwrite a completed command on a hash/epoch attack.
            if(reserved && this.has(request,"ID") && this.has(request,"RequestHash") && this.has(this.Cache,request.ID.tostring())){
                local current=this.Cache[request.ID.tostring()];
                if(this.has(current,"Pending") && current.RequestHash==request.RequestHash)this.remember(request.ID,reply);
            }
            return reply;
        }
    },
    function frontendReply(data){
        local request=data.Request;this.authorize(request);local key=request.ID.tostring();
        if(!(key in this.Cache) || !this.has(this.Cache[key],"Pending") || this.Cache[key].RequestHash!=request.RequestHash)throw "Foreign frontend reply";
        local response=null;
        try{
            if(typeof data.Success!="bool" || (data.Error!=null && typeof data.Error!="string"))throw "Malformed frontend result";
            if(data.Error!=null && data.Error.len()>2048)throw "Frontend error bound exceeded";
            local result=this.plain(data.Result);
            if(this.has(this.Cache[key],"MenuPopup"))result=this.MenuPopup.finish(request,this.Cache[key].MenuPopup,data.Success,result);
            response=this.response(request,data.Success,result,data.Error);
        }catch(error){response=this.response(request,false,null,error.tostring());}
        return this.remember(request.ID,response);
    },
    function require(ok,message){if(!ok)throw message;this.Checks++;},
    function receipt(id,facts=null){
        foreach(row in this.Receipts)if(row.ID==id)throw "Duplicate receipt identity";
        this.Receipts.push({ID=id,Epoch=this.Epoch,Day=::World.getTime().Days,Facts=this.plain(facts)});
        ::logInfo("[AgentBridge] PASS id="+id);
    },
    function job(fn,ready=null,owner=null){
        if(owner==null)owner=this.owned() ? ::World.Assets.getName():this.Config.Company;
        if(!this.allowedCompany(owner))throw "Unknown job owner";
        this.Jobs.push({Fn=fn,Ready=ready,Owner=owner});
    },
    function runJobs(world){
        if(this.Stopped || ::Time.getRealTimeF()<this.Next || !this.owned())return;
        try{
            if(this.WorldStep!=null)this.WorldStep(world);
            if(this.Index<this.Jobs.len()){
                local job=this.Jobs[this.Index];
                if(::World.Assets.getName()!=job.Owner)throw "Job belongs to a different company";
                if(job.Ready==null ? this.ready():job.Ready(world)){job.Fn(world);this.Index++;}
            }
        }catch(error){this.Stopped=true;this.Errors.push({Index=this.Index,Epoch=this.Epoch,Error=error.tostring()});world.setPause(true);::logInfo("[AgentBridge] FAIL job="+this.Index+" error="+error);}
    },
    function tick(mode,state){
        this.Mode=mode;this.State=state;
        if(mode=="menu" && this.QuitAt!=null && ::Time.getRealTimeF()>=this.QuitAt){state.main_menu_module_onQuitPressed();return;}
        if(this.Screen==null && ::MSU.SettingsScreen.m.JSHandle!=null){this.Screen=::new("scripts/ui/screens/agent_bridge_screen");this.Screen.connect();}
        if(mode=="world")this.runJobs(state);
    }
};
