local B=::AgentBridge;
B.register("bridge.status",function(args){return ::AgentBridge.context();},"any");
B.register("bridge.actions",function(args){local rows=[];foreach(name,action in ::AgentBridge.Actions)rows.push({Name=name,Scope=action.Scope});return rows;},"any");
B.register("application.quit",function(args){::AgentBridge.QuitAt=::Time.getRealTimeF()+1.0;return {Requested=true};},"menu");
B.register("jobs.status",function(args){local b=::AgentBridge;return {Index=b.Index,Total=b.Jobs.len(),Checks=b.Checks,Stopped=b.Stopped,Errors=b.Errors,Receipts=b.Receipts};},"owned");
B.register("campaign.start",function(args){
    local b=::AgentBridge,w=b.State;
    if(::MSU.SettingsScreen.m.JSHandle==null || !w.m.MainMenuScreen.isMainMenuVisible())throw "Main menu/settings connection not ready";
    local company=("Company" in args ? args.Company:b.Config.Company);if(!b.allowedCompany(company))throw "Foreign campaign name";
    w.campaign_menu_module_onStartPressed({Name=company,Banner=::Const.PlayerBanners[0],
        Difficulty=("Difficulty" in args ? args.Difficulty:0),EconomicDifficulty=0,BudgetDifficulty=0,
        Ironman=("Ironman" in args && args.Ironman),ExplorationMode=false,GreaterEvil=0,PermanentDestruction=false,
        Seed=b.nativeSeed("Seed" in args ? args.Seed:"18427"),StartingScenario=("Origin" in args ? args.Origin:"scenario.southern_quickstart")});
    return {Requested=true,Company=company};
},"menu");
B.register("settings.accept_defaults",function(args){
    if(!::MSU.SettingsScreen.isVisible() || ::MSU.SettingsScreen.isAnimating())throw "New campaign settings are not ready";
    ::MSU.SettingsScreen.onSaveButtonPressed({});return {Requested=true};
},"menu");
B.register("world.pause",function(args){::AgentBridge.State.setPause(args.Paused);return {Paused=args.Paused};},"owned");
B.register("world.roster",function(args){local rows=[];foreach(actor in ::World.getPlayerRoster().getAll())rows.push({ID=actor.getID(),Name=actor.getName(),Alive=actor.isAlive(),Battles=actor.getLifetimeStats().Battles,Kills=actor.getLifetimeStats().Kills});return rows;},"owned");
B.register("world.inventory",function(args){local rows=[];foreach(index,item in ::World.Assets.getStash().getItems())if(item!=null)rows.push({Index=index,ID=item.getID(),Name=item.getName(),Condition=item.getCondition(),ConditionMax=item.getConditionMax(),ClassNameHash=item.ClassNameHash});return {Money=::World.Assets.getMoney(),Items=rows};},"owned");
B.register("world.settlements",function(args){local rows=[];foreach(town in ::World.EntityManager.getSettlements())rows.push({ID=town.getID(),Name=town.getName(),Discovered=town.isDiscovered(),Allied=town.isAlliedWithPlayer(),X=town.getTile().SquareCoords.X,Y=town.getTile().SquareCoords.Y});return rows;},"owned");
B.register("event.inspect",function(args){
    local e=::World.Events.m.ActiveEvent;if(e==null)return null;
    local options=[];foreach(index,option in e.m.ActiveScreen.Options)options.push({Index=index,Text=option.Text});
    return {ID=e.getID(),Screen=e.m.ActiveScreen.ID,Text=e.m.ActiveScreen.Text,Options=options,
        Visible=::AgentBridge.State.m.EventScreen.isVisible(),Animating=::AgentBridge.State.m.EventScreen.isAnimating()};
},"owned");
B.register("event.choose",function(args){
    local b=::AgentBridge,e=::World.Events.m.ActiveEvent,screen=b.State.m.EventScreen;
    if(e==null || !screen.isVisible() || screen.isAnimating() || e.getID()!=args.Event
        || typeof args.Index!="integer" || args.Index<0 || args.Index>=e.m.ActiveScreen.Options.len())throw "Stale/unavailable event option";
    screen.onButtonPressed(args.Index);return {Dispatched=true};
},"owned");
B.register("campaign.save",function(args){
    local b=::AgentBridge,name=b.checkpoint(args.Suffix);b.State.saveCampaign(name);return {Requested=true,Name=name};
});
B.register("campaign.load",function(args){
    local b=::AgentBridge,name=b.checkpoint(args.Suffix,("Company" in args ? args.Company:null));if(!::World.canLoad(name))throw "Owned checkpoint absent";
    b.State.campaign_menu_module_onLoadPressed(name);return {Requested=true,Name=name};
},"any");
B.register("campaign.exit",function(args){::AgentBridge.State.exitGame();return {Requested=true};},"world");
B.register("campaign.autosave",function(args){
    local b=::AgentBridge;if(!::World.Assets.isIronman() || !b.State.m.IsAutosaving || b.SuppressAutosaves)throw "Actual Ironman autosaving must be enabled";
    local name=::World.Assets.getName()+"_"+::World.Assets.getCampaignID();
    b.State.autosave();return {Requested=true,Name=name};
},"world");
B.register("campaign.load_native",function(args){
    local b=::AgentBridge,name=args.Name,company=("Company" in args ? args.Company:b.Config.Company);
    if(!b.allowedCompany(company) || !b.safeCheckpointPart(name) || name.find(company+"_")!=0)throw "Foreign or unsafe native checkpoint";
    if(!::World.canLoad(name))throw "Owned native checkpoint absent";
    b.State.campaign_menu_module_onLoadPressed(name);return {Requested=true,Name=name};
},"any");
B.register("dev.eval",function(args){
    local b=::AgentBridge;if(!b.Config.AllowScripts)throw "Developer scripts disabled";
    if(typeof args.Code!="string" || args.Code.len()>131072)throw "Developer script bound";
    return compilestring("return function(){"+args.Code+"};")().bindenv(b.State)();
},"owned");
