this.agent_bridge_screen <- this.inherit("scripts/mods/msu/ui_screen",{
    m={ID="AgentBridgeScreen"},
    function create(){this.m.ID="AgentBridgeScreen";},
    function onBridgeConfig(){
        local c=::AgentBridge.Config;return {Session=c.Session,Token=c.Token,Port=c.Port,Protocol=1,AllowScripts=c.AllowScripts,
            AllowMSUUpdates=::AgentBridge.MenuPopup.enabled()};
    },
    function onBridgeStatus(){return ::AgentBridge.context();},
    function onScreenDisconnected(){
        this.m.JSHandle=null;
        if(::AgentBridge.Screen==this)::AgentBridge.Screen=null;
    },
    function onBridgeCommand(data){return ::AgentBridge.command(data);},
    function onBridgeFrontend(data){
        try{return ::AgentBridge.frontendReply(data);}
        catch(error){return ::AgentBridge.response((::AgentBridge.has(data,"Request") ? data.Request:null),false,null,error.tostring());}
    }
});
