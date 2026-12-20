// Run with Node.js and the npm dependencies listed in README.md.
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {gzipSync} from 'node:zlib';
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {MeshoptDecoder} from 'meshoptimizer';

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder': MeshoptDecoder});
const original = {
  lod0: '77022c6c7b9f72633af2e0b9e28a010ee856ebbaaa4e1ffa5d5559756e520e54',
  lod2: '08913137a795d96be688f120a16e629de58659e98034b3ac0958b813eb69f475',
};
const sha = b => createHash('sha256').update(b).digest('hex');
const colors = {};
const meshes = {};
const aliases = {
  cockpit_grey:'dark_duct', seat_fabric:'dark_duct', panel_black:'dark_duct',
  display:'dark_duct', probe_metal:'bare_metal', fan_titanium:'exhaust_metal',
  window_frame:'exhaust_metal', landing_light:'strobe_white',
};
for (const [level, hash] of Object.entries(original)) {
  const bytes = readFileSync(join(process.argv[2], level+'.glb'));
  if (sha(bytes) !== hash) throw new Error('Unrecognised source '+level);
  const root = (await io.readBinary(bytes)).getRoot();
  const groups = {};
  let omitted = 0;
  for (const node of root.listNodes()) {
    if (!node.getMesh()) continue;
    if (node.getName()==='gear_nose_mesh') { omitted++; continue; }
    const m=node.getWorldMatrix();
    const determinant=m[0]*(m[5]*m[10]-m[6]*m[9])+m[1]*(m[6]*m[8]-m[4]*m[10])+m[2]*(m[4]*m[9]-m[5]*m[8]);
    const fmt = a => a.map(n=>n.toFixed(6)).join(' ');
    for (const primitive of node.getMesh().listPrimitives()) {
      if (primitive.getMode()!==4) throw new Error('Expected triangles');
      const material=primitive.getMaterial();
      const label=material.getName().replace(/_2s$/, '');
      const group=aliases[label] || label;
      if (!aliases[label]) colors[group]=material.getBaseColorFactor().slice(0,3).map(n=>+n.toFixed(4));
      const {v,vn,f} = groups[group] ??= {v:[],vn:[],f:[]};
      const start=v.length+1;
      const pos=primitive.getAttribute('POSITION');
      const normals=primitive.getAttribute('NORMAL');
      for (let i=0;i<pos.getCount();i++) {
        const [x,y,z]=pos.getElement(i,[]);
        const [X,Y,Z]=[0,1,2].map(j=>m[j]*x+m[j+4]*y+m[j+8]*z+m[j+12]);
        v.push('v '+fmt([17.05-Z,-X,Y]));
        const [a,b,c]=normals.getElement(i,[]);
        const [p,q,r]=[0,1,2].map(j=>{
          const u=(j+1)%3, t=(j+2)%3;
          return (a*(m[u+4]*m[t+8]-m[t+4]*m[u+8]) +
                  b*(m[u+8]*m[t]-m[t+8]*m[u]) +
                  c*(m[u]*m[t+4]-m[t]*m[u+4]))/determinant;
        });
        const norm=Math.hypot(p,q,r);
        if (!(norm>0)) throw new Error('Degenerate normal');
        vn.push('vn '+fmt([-r/norm,-p/norm,q/norm]));
      }
      const indices=primitive.getIndices().getArray();
      for (let i=0;i<indices.length;i+=3) {
        const ids=(determinant>0?[0,1,2]:[0,2,1]).map(j=>start+indices[i+j]);
        f.push('f '+ids.map(n=>n+'//'+n).join(' '));
        // OGRE's OBJ importer culls the back of thin nacelles and wheel rims.
        if (material.getDoubleSided() || node.getName().startsWith('nacelle_')) {
          f.push('f '+ids.reverse().map(n=>n+'//'+n).join(' '));
        }
      }
    }
  }
  if (omitted!==1) throw new Error('Unexpected nose gear count');
  meshes[level]={};
  for (const [group,{v,vn,f}] of Object.entries(groups)) {
    const data=Buffer.from([...v,...vn,...f,''].join('\n'));
    writeFileSync(join(process.argv[3],level+'-'+group+'.obj.gz'),gzipSync(data,{level:9}));
    meshes[level][group]={triangles:f.length,sha256:sha(data)};
  }
  console.log(level,Object.keys(groups),Object.values(groups).reduce((n,g)=>n+g.f.length,0));
}
colors.cockpit_glass=[.055,.105,.155];
if (Object.keys(meshes.lod0).some(k=>!colors[k]||!meshes.lod2[k])) throw new Error('Mismatched materials');
writeFileSync(join(process.argv[3],'manifest.json'),JSON.stringify({original,colors,meshes},null,2)+'\n');
