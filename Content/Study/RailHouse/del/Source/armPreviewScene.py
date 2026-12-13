import unreal as u
print([k for k in dir(u) if 'Iterator' in k or 'Preview' in k and 'MeshComponent' in k])
print([k for k in dir(u.SkeletalMeshComponent) if any(x in k for x in ['tick','refresh','position','initialize','animation'])])
print([k for k in dir(u) if 'Preview' in k and ('Subsystem' in k or 'Library' in k)])

