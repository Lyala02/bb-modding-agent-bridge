"""Independent native framework checks. Explicit developer scripts and UI fixture."""
import time
from bb_agent_bridge.client import ActionError
from bb_agent_bridge.files import write


def wait(client,test,timeout=90,accept_defaults=False):
    deadline=time.monotonic()+timeout;started=time.time();accepted=False
    while time.monotonic()<deadline:
        try:
            state=client.status()
        except (FileNotFoundError,TimeoutError):
            time.sleep(.25);continue
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('Expected native state did not arrive')
        if state.get('HostReceived',0)>=started:
            if (accept_defaults and not accepted and state.get('Mode')=='menu'
                and state.get('SettingsVisible') and not state.get('SettingsAnimating')):
                accepted=True
                client.call('settings.accept_defaults',epoch=state['Epoch'],timeout=remaining)
                started=time.time()
                time.sleep(.25);continue
            if test(state):return state
        time.sleep(.25)
    raise TimeoutError('Expected native state did not arrive')


def run(client, session):
    cases=[]
    def record(name,facts=None):
        cases.append({'case':name,'passed':True,'facts':facts})
        write(session/'scenario-progress.json',{'cases':cases})
    assert client.call('campaign.start',{'Ironman':False,'Seed':18427,'Origin':'scenario.southern_quickstart'})['Requested']
    wait(client,lambda state:state['Mode']=='world' and state['Owned'],accept_defaults=True)
    wait(client,lambda state:state['EventID']=='event.southern_quickstart_scenario_intro' and state['EventVisible'] and not state['EventAnimating'])
    assert client.call('event.choose',{'Event':'event.southern_quickstart_scenario_intro','Index':0})['Dispatched']
    wait(client,lambda state:state['Ready']);client.call('world.pause',{'Paused':True})
    record('native_campaign_and_event')
    roster=client.call('world.roster');assert len(roster)==3 and all(row['Alive'] for row in roster)
    record('independent_native_roster',roster)
    before=client.call('world.inventory');assert before['Money']>0
    client.call('campaign.save',{'Suffix':'Before'})
    previous=client.status()['Epoch'];client.call('campaign.load',{'Suffix':'Before'})
    wait(client,lambda state:state['Ready'] and state['Epoch']>previous)
    assert client.call('world.inventory')==before
    record('actual_save_load_inventory',before)
    money_type=client.script('return {Type=typeof ::World.Assets.getMoney(),Money=::World.Assets.getMoney()};')
    assert money_type['Type']=='float' and money_type['Money']==before['Money']
    record('native_f32_after_load',money_type)
    client.script('local b=::AgentBridge;b.SampleEffects <- 0;b.register("sample.effect",function(args){::AgentBridge.SampleEffects++;return {Count=::AgentBridge.SampleEffects};},"owned");return true;')
    assert client.call('sample.effect')['Count']==1
    original=client.last_response
    replay=client.script('local b=::AgentBridge;return b.command({Protocol=1,Session=b.Config.Session,Token=b.Config.Token,ID='+str(original['ID'])+',Epoch=b.Epoch,RequestHash="'+original['RequestHash']+'",Action="sample.effect",Args={}});')
    assert replay['Success'] and replay['Result']['Count']==1
    assert client.script('return ::AgentBridge.SampleEffects;')==1
    record('actual_native_duplicate_guard')
    try:client.call('bridge.status',epoch=0)
    except ActionError as error:assert 'Stale epoch' in str(error)
    else:raise AssertionError('Native stale epoch accepted')
    record('actual_native_stale_epoch')
    create="var old=document.activeElement;window.AgentBridgeProbe={Clicks:0,Keys:0,Previous:old};var node=$('<button type=\"button\" id=\"agent-bridge-probe\">Bridge probe</button>').css({position:'absolute',left:'20px',bottom:'100px',width:'98px',height:'36px'}).appendTo('.root-screen');node.on('click',function(){window.AgentBridgeProbe.Clicks++;});node.on('keydown',function(e){e.stopPropagation();window.AgentBridgeProbe.Keys++;});return {Created:node.length===1};"
    assert client.call('dev.js',{'Code':create})['Created']
    geometry=client.call('ui.inspect',{'Selector':'#agent-bridge-probe'})
    assert len(geometry)==1 and geometry[0]['Visible'] and not geometry[0]['Disabled']
    assert geometry[0]['Box']['W']>0 and geometry[0]['Box']['H']>0
    assert client.call('ui.click',{'Selector':'#agent-bridge-probe'})['Dispatched']
    assert client.call('ui.focus',{'Selector':'#agent-bridge-probe'})['Focused']
    assert client.call('ui.key',{'Selector':'#agent-bridge-probe','Code':9,'Key':'Tab'})['Dispatched']
    assert client.call('dev.js',{'Code':'return {Clicks:window.AgentBridgeProbe.Clicks,Keys:window.AgentBridgeProbe.Keys};'})=={'Clicks':1,'Keys':1}
    record('actual_coherent_controls_fixture',geometry)
    client.call('dev.js',{'Code':"$('#agent-bridge-probe').remove();if(window.AgentBridgeProbe.Previous)window.AgentBridgeProbe.Previous.focus();delete window.AgentBridgeProbe;return true;"})
    client.call('sample.review_checkpoint',{'Seconds':30})
    record('screenshot_checkpoint_open')
    wait(client,lambda state:state['Index']==state['Jobs'] and state['Receipts']==1)
    record('native_job_queue_and_review_pause')
    return {'schema':1,'all_passed':True,'cases':cases,'fixture':'Synthetic Coherent button only; no natural-balance claim'}
