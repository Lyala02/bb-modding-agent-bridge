// Owned native-language fixtures; not a live Coherent/native-game acceptance run.
::Now <- 1.0;
::Time <- {getRealTimeF=function(){return ::Now;}};
::AgentBridgeConfig <- {Session="sample",Token="test",Company="AB sample",AllowScripts=true};
dofile("mod/agent_bridge/runtime.nut");
dofile("mod/agent_bridge/menu_popup.nut");
local B=::AgentBridge;
B.Screen={m={JSHandle={}}};
B.context=function(){return {Mode=this.Mode,Epoch=this.Epoch};};
B.owned=function(){return false;};
::PopupChecks <- 0;
function check(value,message){if(!value)throw message;::PopupChecks++;}
::Hidden <- false;::Loading <- false;::Backsteps <- false;::Settings <- false;::Menu <- true;::HideEffects <- 0;::HideThrow <- false;
::MSU <- {
    Serialization={IsLoading=false},
    SettingsScreen={isVisible=function(){return ::Settings;},isAnimating=function(){return false;}}
};
::PopupMethods <- {
    isVisible=function(){return this.m.Visible;},isAnimating=function(){return this.m.Animating;},isForceQuitting=function(){return this.m.ForceQuit;},
    addMessage=function(value){},setState=function(value){},setInfoText=function(value){},setTitle=function(value){},setForceQuit=function(value){this.m.ForceQuit=value;},clear=function(){},connect=function(){},
    hide=function(){::HideEffects++;if(::HideThrow)throw "after dispatch";}
};
function popup(){local result={m={JSHandle={},ForceQuit=false,Visible=true,Animating=false}};result.setdelegate(::PopupMethods);return result;}
::MSU.Popup <- popup();
B.State={isInLoadingScreen=function(){return ::Loading;},m={
    MenuStack={hasBacksteps=function(){return ::Backsteps;}},
    MainMenuScreen={m={JSHandle={}},isMainMenuVisible=function(){return ::Menu;},isAnimating=function(){return false;}}
}};
::NextID <- 0;
function command(action,args={}){return {Protocol=1,Session="sample",Token="test",ID=++::NextID,Epoch=::AgentBridge.Epoch,
    RequestHash="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",Action=action,Args=args};}
function frontend(request,result){return ::AgentBridge.frontendReply({Request=request,Success=true,Result=result,Error=null});}
function view(){return {Snapshot="opaque",Title="Info Popup",Updates=[{Name="Fixture Mod",Version="1.2.3"}],State="Full",Generation=1};}
function inspect(){local request=command("menu.msu_updates.inspect");local reply=::AgentBridge.command(request);if(!reply.Success || !reply.Frontend)throw "inspection dispatch failed";return frontend(request,view());}
function ack(){return command("menu.msu_updates.ack",{Snapshot="opaque"});}
function proof(){return {Snapshot="opaque",Validated=true,Generation=1};}
check(!B.command(command("menu.msu_updates.inspect")).Success && ::HideEffects==0,"legacy missing capability stays disabled even with scripts enabled");
B.Config.AllowMSUUpdates <- false;
check(!B.command(command("menu.msu_updates.inspect")).Success,"explicit false capability stays disabled");
B.Config.AllowMSUUpdates=true;B.Config.AllowScripts=false;
::MSU.Popup.m.Visible=false;::MSU.Popup.m.Animating=true;
local absent=B.command(command("menu.msu_updates.inspect"));
check(!absent.Success && absent.Error=="Visible MSU popup required","hidden animating popup is absent before animation admission");
check(::HideEffects==0 && B.MenuPopup.Lease==null && B.MenuPopup.Popup==null && ::MSU.Popup.m.Animating,"absence neither hides, watches, leases nor rewrites native state");
::MSU.Popup.m.Visible=true;
local moving=B.command(command("menu.msu_updates.inspect"));
check(!moving.Success && moving.Error=="MSU popup is animating" && ::HideEffects==0,"visible animation still rejects before native effects");
::MSU.Popup.m.Visible=false;::MSU.Popup.m.Animating=false;
absent=B.command(command("menu.msu_updates.inspect"));
check(!absent.Success && absent.Error=="Visible MSU popup required" && ::HideEffects==0,"ordinary hidden popup remains absent without native effect");
::MSU.Popup.m.Visible=true;
check(inspect().Success,"independent capability permits fixed inspection without scripts");
check(::MSU.Popup.addMessage!=::PopupMethods.addMessage && popup().addMessage==::PopupMethods.addMessage,"mutation observers shadow only actual singleton and preserve delegated prototype");
check(!B.command(command("ui.click",{Selector="button"})).Success,"generic main-menu ui remains rejected");
check(!B.command(command("dev.js",{Code="return true"})).Success,"generic main-menu scripts remain rejected");
check(!B.command(command("menu.msu_updates.inspect",{Selector="button"})).Success,"arbitrary selectors rejected");
local request=ack();check(B.command(request).Frontend,"ack requires frontend validation before native effect");
check(::HideEffects==0 && !B.command(request).Success,"pending duplicate cannot hide");
local result=frontend(request,proof());
check(result.Success && result.Result.Requested && ::HideEffects==1,"native hide called once after validated snapshot");
check(B.command(request).Success && ::HideEffects==1,"completed exact ack returns cached result");
check(!B.command(ack()).Success && ::HideEffects==1,"consumed snapshot cannot issue a second hide with a new identity");
local status=command("menu.msu_updates.status",{Snapshot="opaque"});check(B.command(status).Frontend,"settlement is a separate read-only observation");
result=frontend(status,{Snapshot="opaque",State="Settled",Generation=1});
check(result.Success && !result.Result.Settled,"frontend Small alone cannot establish native settlement");
::MSU.Popup.m.Visible=false;::MSU.Popup.m.Animating=true;
status=command("menu.msu_updates.status",{Snapshot="opaque"});B.command(status);
check(!frontend(status,{Snapshot="opaque",State="Settled",Generation=1}).Result.Settled,"native animation remains requested");
::MSU.Popup.m.Animating=false;
status=command("menu.msu_updates.status",{Snapshot="opaque"});B.command(status);
check(frontend(status,{Snapshot="opaque",State="Settled",Generation=1}).Result.Settled && ::HideEffects==1,"native hidden and frontend Small establish settlement without another hide");
::MSU.Popup.m.Visible=true;
inspect();request=ack();B.command(request);::MSU.Popup.setForceQuit(true);
check(!frontend(request,proof()).Success && ::HideEffects==1,"ForceQuit race refused before native hide");
::MSU.Popup.setForceQuit(false);inspect();request=ack();B.command(request);::MSU.Popup.addMessage({});
check(!frontend(request,proof()).Success && ::HideEffects==1,"queued native content mutation invalidates frontend proof");
inspect();request=ack();B.command(request);::MSU.Popup=popup();
check(!frontend(request,proof()).Success && ::HideEffects==1,"popup replacement invalidates in-flight proof");
inspect();request=ack();B.command(request);::Settings=true;
check(!frontend(request,proof()).Success && ::HideEffects==1,"settings opening invalidates pending ack");
::Settings=false;inspect();request=ack();B.command(request);::Backsteps=true;
check(!frontend(request,proof()).Success && ::HideEffects==1,"backstep race invalidates pending ack");
::Backsteps=false;inspect();request=ack();B.command(request);::Loading=true;
check(!frontend(request,proof()).Success && ::HideEffects==1,"loading race invalidates pending ack");
::Loading=false;inspect();request=ack();B.command(request);B.Epoch++;
local refused=false;try{frontend(request,proof());}catch(error){refused=true;}
check(refused && ::HideEffects==1,"epoch change rejects callback without native effect");
B.Mode="world";
check(!B.command(command("menu.msu_updates.inspect")).Success,"foreign campaign rejects fixed menu capability");
B.Mode="menu";::MSU.Popup.m.ForceQuit=true;
check(!B.command(command("menu.msu_updates.inspect")).Success,"ForceQuit notice never enters frontend path");
::MSU.Popup.m.ForceQuit=false;::MSU.Popup.m.Animating=true;
check(!B.command(command("menu.msu_updates.inspect")).Success,"animation rejects inspection");
::MSU.Popup.m.Animating=false;
inspect();request=ack();B.command(request);B.Screen={m={JSHandle={}}};
check(!frontend(request,proof()).Success && ::HideEffects==1,"Bridge reconnection invalidates an in-flight proof");
request=command("menu.msu_updates.inspect");B.command(request);local unknown=view();unknown.Updates=[];
check(!frontend(request,unknown).Success && ::HideEffects==1,"unknown/empty update schema cannot authorize hide");
inspect();::Now+=6.0;
check(!B.command(ack()).Success && ::HideEffects==1,"snapshot lease expires");
inspect();::Now-=1.0;
check(!B.command(ack()).Success && ::HideEffects==1,"backward native clock invalidates an unconsumed snapshot");
inspect();request=ack();B.command(request);::Now-=1.0;
check(!frontend(request,proof()).Success && ::HideEffects==1,"backward native clock invalidates pending acknowledgement before hide");
inspect();request=ack();B.command(request);local malformed=proof();malformed.Generation=2;
check(!frontend(request,malformed).Success && ::HideEffects==1,"frontend generation mismatch rejects ack");
inspect();request=ack();B.command(request);::HideThrow=true;
check(!frontend(request,proof()).Success && ::HideEffects==2,"native post-effect throw is retained as failure");
check(!B.command(request).Success && !B.command(ack()).Success && ::HideEffects==2,"unknown failed effect is never replayed by either request identity or consumed lease");
::MSU.Popup=popup();::MSU.Popup.clear <- null;
check(!B.command(command("menu.msu_updates.inspect")).Success && !B.command(command("menu.msu_updates.inspect")).Success,"unsupported native method surface never becomes trusted after partial setup");
print("BRIDGE_MENU_POPUP PASS "+::PopupChecks+" checks\n");
