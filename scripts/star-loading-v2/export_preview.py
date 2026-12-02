"""Write a separate local V2 derivative only after source QA passes."""
import bpy,sys,json,os
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path.insert(0,ROOT+'/scripts/star-loading')
import export_hands
qa=ROOT+'/qa/star-loading-v2'
assert json.load(open(qa+'/stage2-asset-qa.json'))['pass'],'Asset QA has unresolved errors'
assert not json.load(open(qa+'/full-motion-audit.json'))['failures'],'Source cord audit has unresolved intersections'
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working']
assert all(bpy.data.objects['ARM_'+s+'_Hand'].animation_data.action.name.startswith('V2_Star_Loading_') for s in ['Right','Left'])
os.makedirs(qa+'/exports',exist_ok=True)
export_hands.run(qa+'/exports/star-hands-v2.glb')
