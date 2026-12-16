local B=::AgentBridge;
B.withEvent <- function(operation){
    local previous=this.AllowEvent;this.AllowEvent=true;
    try{local result=operation();this.AllowEvent=previous;return result;}
    catch(error){this.AllowEvent=previous;throw error;}
};
B.nativeSeed <- function(value){
    if(typeof value!="string" && typeof value!="integer")throw "Seed must be native text or an integer";
    local text=value.tostring();if(text.len()==0 || text.len()>32)throw "Seed text bound";
    foreach(ch in text)if(ch<32 || ch==47 || ch==92)throw "Invalid seed text";
    return text;
};
B.unwrap <- function(value){
    if(typeof value=="instance" && "WeakTableRef" in getroottable() && value instanceof ::WeakTableRef)
        return value.isNull() ? null:value.get();
    return value;
};
B.snapshotFlags <- function(flags){
    local result={};foreach(key,row in this.fields(flags.m)){
        if(row.Key!=key)throw "Malformed native scalar flags";
        result[key] <- this.plain(row.Value);
    }return result;
};
B.snapshotFields <- function(item){
    local fields=this.fields(item.m),arrays={};foreach(key,value in fields)if(typeof value=="array")arrays[key] <- clone value;
    return {Object=item,Constructor=item.ClassNameHash,Fields=fields,Arrays=arrays,
        Flags=(this.has(fields,"Flags") && fields.Flags!=null ? this.snapshotFlags(fields.Flags):null)};
};
B.sameFields <- function(snapshot,skip=null){
    local fields=this.fields(snapshot.Object.m);
    if(snapshot.Object.ClassNameHash!=snapshot.Constructor || fields.len()!=snapshot.Fields.len())return false;
    foreach(key,value in snapshot.Fields)if((skip==null || skip.find(key)==null) && (!(key in fields) || fields[key]!=value))return false;
    foreach(key,values in snapshot.Arrays){
        if(typeof fields[key]!="array" || fields[key].len()!=values.len())return false;
        foreach(index,value in values)if(fields[key][index]!=value)return false;
    }
    if(snapshot.Flags!=null){
        if(!this.has(fields,"Flags") || fields.Flags==null)return false;
        local flags=this.snapshotFlags(fields.Flags);if(flags.len()!=snapshot.Flags.len())return false;
        foreach(key,value in snapshot.Flags)if(!(key in flags) || flags[key]!=value)return false;
    }
    return true;
};
B.landRoute <- function(origin,target,maxDistance=18,maxSteps=64){
    if(origin.ID==target.ID || maxSteps<1 || maxSteps>1024 || maxDistance<1)return false;
    local navigator=::World.getNavigator(),settings=navigator.createSettings();
    settings.ActionPointCosts=::Const.World.TerrainTypeNavCost;settings.RoadMult=1.0/::Const.World.MovementSettings.RoadMult;
    local path=navigator.findPath(origin,target,settings,0),previous=origin,distance=0;
    if(path.isEmpty())return false;
    for(local index=0;index<maxSteps && !path.isEmpty();index++){
        local tile=::World.getTile(path.getCurrent());
        if(tile.Type==::Const.World.TerrainType.Ocean || tile.Type==::Const.World.TerrainType.Mountains)return false;
        distance+=previous.getDistanceTo(tile);if(distance>maxDistance)return false;
        previous=tile;path.pop();
    }return path.isEmpty() && previous.ID==target.ID;
};
B.safeCheckpointPart <- function(value,maximum=150){
    if(typeof value!="string" || value.len()==0 || value.len()>maximum || value[0]==32 || value[value.len()-1]==32 || value[value.len()-1]==46)return false;
    foreach(ch in value)if(ch<32 || ch==127 || "<>:\"/\\|?*".find(format("%c",ch))!=null)return false;
    local at=value.find("."),stem=(at==null ? value:value.slice(0,at)).toupper();
    if(["CON","PRN","AUX","NUL"].find(stem)!=null)return false;
    foreach(prefix in ["COM","LPT"])foreach(n in ["1","2","3","4","5","6","7","8","9","¹","²","³"])if(stem==prefix+n)return false;
    return true;
};
B.checkpoint <- function(suffix,company=null){
    if(!this.safeCheckpointPart(suffix,50))throw "Invalid checkpoint suffix";
    if(company==null)company=this.owned() ? ::World.Assets.getName():this.Config.Company;
    if(!this.allowedCompany(company))throw "Foreign checkpoint company";
    return company+" "+suffix;
};
B.save <- function(suffix){local b=this;this.job(function(w){w.saveCampaign(b.checkpoint(suffix));b.Next=::Time.getRealTimeF()+2.0;});};
B.reload <- function(suffix,verify){local b=this,old=0;
    this.job(function(w){old=b.Epoch;w.campaign_menu_module_onLoadPressed(b.checkpoint(suffix));b.Next=::Time.getRealTimeF()+3.0;});
    this.job(function(w){verify(w);},function(w){return b.Epoch>old && b.ready();});
};
B.waitSeconds <- function(seconds){local b=this;this.job(function(w){b.Next=::Time.getRealTimeF()+seconds;});};
B.waitDay <- function(day,prepare=null){
    local b=this;this.job(function(w){w.setPause(true);w.m.LastWorldSpeedMult=1.0;},function(w){
        if(::World.getTime().Days>=day){w.setPause(true);w.m.LastWorldSpeedMult=1.0;return b.ready();}
        if(prepare!=null)prepare(w);w.setAutoPause(false);w.setPause(false);w.m.LastWorldSpeedMult=1000.0;return false;
    });
};
B.event <- function(id,choices,verify=null){local b=this,phase=0,index=0;
    this.job(function(w){if(verify!=null)verify(w);},function(w){
        if(phase==0){if(!b.ready())return false;w.setPause(false);
            local ok=b.withEvent(function(){return ::World.Events.fire(id,false);});b.require(ok,"Native event refused");phase=1;b.Next=::Time.getRealTimeF()+0.7;return false;}
        local e=::World.Events.m.ActiveEvent;
        if(index==choices.len())return e==null;
        if(e==null || !w.m.EventScreen.isVisible() || w.m.EventScreen.isAnimating())return false;
        b.require(e.getID()==id,"Foreign event during scenario");w.m.EventScreen.onButtonPressed(choices[index++]);b.Next=::Time.getRealTimeF()+0.7;return false;
    });
};
B.fixtureBattle <- function(party,id){
    local w=this.State;party=this.unwrap(party);
    if(party==null || !party.isAlive() || party.isPlayerControlled())throw "A live non-player world party is required";
    local p=w.getLocalCombatProperties(party.getPos()),found=false;
    foreach(member in p.Parties)if(this.unwrap(member)==party)found=true;
    if(!found)throw "Target was not admitted by native combat discovery";
    // Native discovery binds both tactical troops and world cleanup. Its party
    // list deliberately excludes the troop-less player world entity. Preserve
    // all discovered participants, including allies; callers isolate the site.
    p.CombatID=id;p.Tile=party.getTile();
    p.IsWithoutAmbience=true;p.IsFogOfWarVisible=false;p.IsFleeingProhibited=false;
    if(w.startScriptedCombat(p,false,false,false)==false)throw "Native scripted combat refused";
};
