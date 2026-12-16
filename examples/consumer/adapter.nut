::AgentBridge.register("sample.observe",function(args){
    local names=[];foreach(actor in ::World.getPlayerRoster().getAll())names.push(actor.getName());
    return {Money=::World.Assets.getMoney(),Names=names,Ironman=::World.Assets.isIronman()};
},"world");
::AgentBridge.register("sample.review_checkpoint",function(args){
    local b=::AgentBridge;
    if(typeof args.Seconds!="integer" || args.Seconds<1 || args.Seconds>120)throw "Review pause must be 1..120 seconds";
    b.waitSeconds(args.Seconds);
    b.job(function(world){::AgentBridge.receipt("sample_visual_checkpoint",{Owned=::AgentBridge.owned()});});
    return {Scheduled=true};
},"world");
