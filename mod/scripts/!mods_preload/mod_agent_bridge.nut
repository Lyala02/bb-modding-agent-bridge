::include("agent_bridge/config");
if(!::AgentBridgeConfig.Enabled)return;
local H=::Hooks.register("mod_agent_bridge","0.2.1","Agent Bridge (developer session)");
H.require("mod_modern_hooks >= 0.6.0","mod_msu >= 1.9.0");
H.queue(">mod_msu",function(){
    ::include("agent_bridge/runtime");
    ::include("agent_bridge/menu_popup");
    ::AgentBridge.Hooks <- H;
    ::include("agent_bridge/actions");
    ::include("agent_bridge/helpers");
    ::Hooks.registerJS("ui/mods/agent_bridge/menu_popup.js");
    ::Hooks.registerJS("ui/mods/agent_bridge/bridge.js");
    ::include("agent_bridge/hooks");
    ::include("agent_bridge/plugins");
    ::logInfo("[AgentBridge] ENABLED version=0.2.1 protocol=1 disposable developer session");
},::Hooks.QueueBucket.VeryLate);
