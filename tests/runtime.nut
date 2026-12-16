::Time <- {getRealTimeF=function(){return 1.0;}};
::AgentBridgeConfig <- {Session="sample",Token="test-token",Company="AB sample",AllowScripts=false};
dofile("mod/agent_bridge/runtime.nut");
local B=::AgentBridge;
dofile("mod/agent_bridge/helpers.nut");
B.Mode="world";B.Epoch=2;
B.owned=function(){return true;};B.ready=function(){return true;};
B.context=function(){return {Epoch=this.Epoch,Mode=this.Mode};};
local checks=0;
function check(value,message){if(!value)throw message;::TestChecks++;}
::TestChecks <- 0;
check(B.nativeSeed(18427)=="18427" && typeof B.nativeSeed(18427)=="string","native campaign seeds use UI text semantics");
check(B.nativeSeed("FINALSEED")=="FINALSEED","native text seed preserved exactly");
local invalidSeed=false;try{B.nativeSeed({});}catch(e){invalidSeed=true;}
check(invalidSeed,"unsupported seed type refused before native campaign start");
check(B.withEvent(function(){return ::AgentBridge.AllowEvent;}) && !B.AllowEvent,"requested native event permission is scoped");
local eventThrew=false;try{B.withEvent(function(){throw "native failure";});}catch(error){eventThrew=true;}
check(eventThrew && !B.AllowEvent,"native event permission restored after interruption");
function request(id=1,action="sample",epoch=2){return {Protocol=1,Session="sample",Token="test-token",ID=id,Epoch=epoch,RequestHash="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",Action=action,Args={}};}
::Effects <- 0;
B.register("sample",function(args){::Effects++;return {Paid=::Effects};});
check(B.command(request()).Success && ::Effects==1,"native action once");
check(B.command(request()).Result.Paid==1 && ::Effects==1,"duplicate returns exact result without repeating effect");
local changed=request();changed.RequestHash="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
check(!B.command(changed).Success && ::Effects==1,"payload reuse rejected");
check(!B.command(request(2,"sample",1)).Success && ::Effects==1,"stale request rejected");
check(!B.command(null).Success && !B.command({}).Success,"malformed requests do not escape into native engine");
check(B.allowedCompany("AB sample") && !B.allowedCompany("foreign"),"default owned company is explicit");
B.Config.Companies <- ["AB sample","AB second"];
check(B.allowedCompany("AB second") && !B.allowedCompany("foreign"),"additional disposable companies are allowlisted");
local inherited={Name="base",Values=[1,2]},middle={},leaf={};middle.setdelegate(inherited);leaf.setdelegate(middle);
check(leaf.len()==0 && !("Name" in leaf) && B.fields(leaf).Name=="base","complete native delegated fields");
local methodObject={};methodObject.setdelegate({getID=function(){return "native";}});
check(B.method(methodObject,"getID") && !B.method(methodObject,"missing"),"native inherited callable lookup");
local item={ClassNameHash=12,m={}};item.m.setdelegate({Condition=10,Values=[1,2],Flags={m={marker={Key="marker",Value=1}}}});
local snapshot=B.snapshotFields(item);
check(B.sameFields(snapshot),"inherited native snapshot identity");
item.m.Values.push(3);check(!B.sameFields(snapshot),"inherited array mutation detected");item.m.Values.pop();
item.m.Flags.m.marker.Value=2;check(!B.sameFields(snapshot),"native scalar flag mutation detected");item.m.Flags.m.marker.Value=1;
item.m.Condition=9;check(!B.sameFields(snapshot) && B.sameFields(snapshot,["Condition"]),"explicit allowed field changes only");
local rejected=false,cycle={};cycle.Self <- cycle;try{B.plain(cycle);}catch(e){rejected=true;}
check(rejected,"cyclic results bounded");
rejected=false;try{B.plain({Callback=function(){}});}catch(e){rejected=true;}
check(rejected,"functions not detached results");
B.register("partial",function(args){::Effects++;throw "after effect";});
check(!B.command(request(3,"partial")).Success && ::Effects==2,"partial native error retained");
check(!B.command(request(3,"partial")).Success && ::Effects==2,"partial effect never automatically replayed");
local frontend=request(4,"ui.click");local pending=B.command(frontend);
check(pending.Frontend && B.Cache["4"].Pending,"frontend effect reserved before dispatch");
check(!B.command(frontend).Success && B.Cache["4"].Pending,"pending duplicate does not destroy reservation or replay");
local done=B.frontendReply({Request=frontend,Success=true,Result={Dispatched=true},Error=null});
check(done.Success && B.command(frontend).Result.Dispatched,"frontend acknowledgement finalizes exact identity");
local invalidFrontend=request(5,"ui.inspect");B.command(invalidFrontend);
local invalidDone=B.frontendReply({Request=invalidFrontend,Success=true,Result={Callback=function(){}},Error=null});
check(!invalidDone.Success && !("Pending" in B.Cache["5"]),"invalid detached native frontend reply retires the reservation");
check(!B.command(invalidFrontend).Success,"duplicate invalid frontend reply returns the cached failure");
local malformedFrontend=request(6,"ui.inspect");B.command(malformedFrontend);
check(!B.frontendReply({Request=malformedFrontend,Success=1,Result=null,Error=null}).Success,"frontend success must be an actual boolean");
for(local id=7;id<140;id++)B.command(request(id));
check(B.Cache.len()==128 && !B.command(request(1)).Success,"bounded cache retains retirement boundary");
B.Epoch++;
check(!B.command(frontend).Success,"load epoch invalidates even previously cached identity");
B.Mode="tactical";
check(B.command(request(140,"ui.inspect",B.Epoch)).Frontend,"owned tactical frontend inspection allowed");
B.Mode="menu";
check(!B.command(request(141,"ui.inspect",B.Epoch)).Success,"campaign frontend unavailable from main menu");
local party={isAlive=function(){return true;},isPlayerControlled=function(){return false;},getPos=function(){return 1;},getTile=function(){return 2;}};
local ally={},troops=[{Native=true}],parties=[party,ally],properties={Parties=parties,Entities=troops,CombatID="",Tile=null,IsWithoutAmbience=false,IsFogOfWarVisible=true,IsFleeingProhibited=true};
B.State={getLocalCombatProperties=function(pos){return properties;},startScriptedCombat=function(p,a,b,c){return true;}};
B.fixtureBattle(party,"sample.battle");
check(properties.Parties==parties && properties.Entities==troops && properties.Parties.len()==2,"native battle participant and world-troop lists preserved exactly");
local invalidParty={isAlive=function(){return true;},isPlayerControlled=function(){return true;}};
rejected=false;try{B.fixtureBattle(invalidParty,"sample.battle");}catch(e){rejected=true;}
check(rejected,"player world entity refused before battle discovery");
foreach(name in ["bad?name","bad*name","bad|name","bad\"name","bad<name","bad>name","tail.","tail "," head","NUL","CON.txt","COM1","LPT³"])
    check(!B.safeCheckpointPart(name),"unsafe Windows native checkpoint refused: "+name);
check(B.checkpoint("Before","AB sample")=="AB sample Before" && B.safeCheckpointPart("A native company_1234"),"normal named and Ironman checkpoint components retained");
print("BRIDGE_RUNTIME PASS "+::TestChecks+" checks\n");
