"""Fresh-process continuation of the native smoke's exact Before checkpoint."""
import time


def run(client,session):
    before_epoch=client.status()['Epoch']
    assert client.call('campaign.load',{'Suffix':'Before'})['Requested']
    deadline=time.monotonic()+90
    while True:
        try:
            state=client.status()
            if state['Ready'] and state['Epoch']>before_epoch:break
        except (FileNotFoundError,TimeoutError):pass
        if time.monotonic()>deadline:raise TimeoutError('Cold native load did not settle')
        time.sleep(.25)
    roster=client.call('world.roster');assert len(roster)==3 and all(row['Alive'] for row in roster)
    facts=client.script('return {Money=::World.Assets.getMoney(),Type=typeof ::World.Assets.getMoney(),Ironman=::World.Assets.isIronman()};')
    assert facts['Money']==2900 and facts['Type']=='float' and facts['Ironman'] is False
    client.call('sample.review_checkpoint',{'Seconds':30})
    deadline=time.monotonic()+60
    while True:
        state=client.status()
        if state['Index']==state['Jobs'] and state['Receipts']==1:break
        if time.monotonic()>deadline:raise TimeoutError('Cold screenshot checkpoint did not complete')
        time.sleep(.25)
    return {'schema':1,'all_passed':True,'cases':[{'case':'actual_cold_checkpoint_load','passed':True,'facts':facts},
        {'case':'cold_native_review_pause','passed':True}]}
