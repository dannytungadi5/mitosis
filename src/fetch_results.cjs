const fs = require('fs');
const { Archil } = require('disk');
const files = [
 'genomes/gen3/gen2-c-mf75b18-m049b6c-mc86a09.json',
 'out/gen3-p15-s20261213.json','out/gen3-p15-s20261214.json','out/gen3-p15-s20261215.json',
 'lineage.json','lineage-gen3.json','lineage-gen3-seeds.json','lineage-final.json',
 'out/final-holdout.json','out/recon-holdout.json',
];
(async () => {
  const apiKey = process.env.ARCHIL_API_KEY;
  const archil = new Archil({ apiKey, region: 'aws-us-east-1' });
  const disk = await archil.disks.get(process.argv[2] || process.env.ARCHIL_DISK_ID);
  for (const rel of files) {
    const body = await disk.getObject(rel);
    const out = '/tmp/mitosis/ui-data/' + rel.replace(/\//g, '__');
    fs.writeFileSync(out, body);
    console.log('got', rel, body.length);
  }
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
