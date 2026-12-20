import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {MeshoptDecoder} from 'meshoptimizer';
import {writeFileSync} from 'node:fs';
import {gzipSync} from 'node:zlib';

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const doc = await io.read(process.argv[2]);
const groups = new Map();
for (const node of doc.getRoot().listNodes()) {
    if (node.getName().includes('tow_bar') || !node.getMesh()) continue;
    const matrix = node.getWorldMatrix();
    for (const primitive of node.getMesh().listPrimitives()) {
        const material = primitive.getMaterial().getName();
        const name = material.includes('body') ? 'body' : material;
        if (!groups.has(name)) groups.set(name, {vertices:[], faces:[], normals:[]});
        const group = groups.get(name);
        const start = group.vertices.length;
        const positions = primitive.getAttribute('POSITION');
        const normals = primitive.getAttribute('NORMAL');
        for(let i=0;i<positions.getCount();i++) {
            const [x,y,z] = positions.getElement(i, []);
            const wx = matrix[0]*x + matrix[4]*y + matrix[8]*z + matrix[12];
            const wy = matrix[1]*x + matrix[5]*y + matrix[9]*z + matrix[13];
            const wz = matrix[2]*x + matrix[6]*y + matrix[10]*z + matrix[14];
            group.vertices.push([wz*.72-2.62,wx*.81,wy*.78]);
            if (normals) {
                const [nx,ny,nz] = normals.getElement(i, []);
                const normal = [matrix[2]*nx+matrix[6]*ny+matrix[10]*nz,
                    matrix[0]*nx+matrix[4]*ny+matrix[8]*nz,
                    matrix[1]*nx+matrix[5]*ny+matrix[9]*nz];
                const mag = Math.hypot(...normal) || 1;
                group.normals.push(normal.map(n=>n/mag));
            } else group.normals.push([0,0,1]);
        }
        const index = primitive.getIndices()?.getArray() ?? Array.from({length:positions.getCount()},(_,i)=>i);
        for (let i=0;i<index.length;i+=3) group.faces.push([...index.slice(i,i+3)].map(v=>v+start+1));
    }
}
for (const [material,group] of groups) {
    const data = [...group.vertices.map(v=>'v '+v.map(n=>n.toFixed(5)).join(' ')),
        ...group.normals.map(v=>'vn '+v.map(n=>n.toFixed(5)).join(' ')),
        ...group.faces.map(v=>'f '+v.map(i=>i+'//'+i).join(' '))];
    writeFileSync(process.argv[3]+'/tug-'+process.argv[4]+'-'+material+'.obj.gz',gzipSync(data.join('\n')+'\n'));
}
