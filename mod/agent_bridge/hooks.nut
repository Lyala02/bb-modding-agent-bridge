local B=::AgentBridge,H=B.Hooks;
H.hook("scripts/states/main_menu_state",function(q){q.onUpdate=@(__original)function(){local result=__original();::AgentBridge.tick("menu",this);return result;};});
H.hook("scripts/states/world_state",function(q){
    q.onInit=@(__original)function(){::AgentBridge.Epoch++;return __original();};
    q.onDeserialize=@(__original)function(input){::AgentBridge.Epoch++;return __original(input);};
    q.onFinish=@(__original)function(){::AgentBridge.Epoch++;return __original();};
    q.onUpdate=@(__original)function(){local result=__original();::AgentBridge.tick("world",this);return result;};
    q.updateCursorAndTooltip=@(__original)function(){if(::AgentBridge.owned() && (::Cursor.getX()==null || ::Cursor.getY()==null))return;return __original();};
    q.autosave=@(__original)function(){if(::AgentBridge.owned() && ::AgentBridge.SuppressAutosaves)return;return __original();};
    q.onProcessInThread=@(__original)function(){if(::AgentBridge.owned() && ::AgentBridge.IsolateAI)return;return __original();};
});
H.hook("scripts/states/tactical_state",function(q){q.onUpdate=@(__original)function(){
    local b=::AgentBridge;if(b.owned() && b.TacticalStep!=null && !b.Stopped)this.m.IsAIPaused=true;
    local result=__original();b.tick("tactical",this);
    if(b.owned() && b.TacticalStep!=null && !b.Stopped && !this.isInLoadingScreen())try{b.TacticalStep(this);}
    catch(error){b.Stopped=true;b.Errors.push({Where="tactical",Error=error.tostring()});::logInfo("[AgentBridge] FAIL tactical="+error);}
    return result;
};});
H.hook("scripts/events/event_manager",function(q){
    q.update=@(__original)function(){if(::AgentBridge.owned() && ::AgentBridge.IsolateEvents && this.m.ActiveEvent==null)return;return __original();};
    q.fire=@(__original)function(id,update=true){
        local b=::AgentBridge;if(b.owned() && b.IsolateEvents && !b.AllowEvent)return false;
        return __original(id,update);
    };
});
H.hook("scripts/entity/world/entity_manager",function(q){q.update=@(__original)function(){if(::AgentBridge.owned() && ::AgentBridge.IsolateAI)return;return __original();};});
