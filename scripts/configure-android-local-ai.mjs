import fs from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const javaRoot = path.join(root, 'android/app/src/main/java');

async function walk(dir) {
  const entries = await fs.readdir(dir, { withFileTypes: true });
  const files = [];
  for (const entry of entries) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) files.push(...await walk(full));
    else if (entry.isFile() && entry.name === 'MainActivity.java') files.push(full);
  }
  return files;
}

const activities = await walk(javaRoot);
if (activities.length !== 1) throw new Error('Se esperaba una única MainActivity.java; se encontraron ' + activities.length);
const activityPath = activities[0];
let activity = await fs.readFile(activityPath, 'utf8');
const match = activity.match(/^\\s*package\\s+([A-Za-z0-9_.]+)\\s*;/m);
if (!match) throw new Error('No se pudo determinar el paquete Android.');
const packageName = match[1];
const packageDir = path.join(javaRoot, ...packageName.split('.'));
await fs.mkdir(packageDir, { recursive: true });
const templatePath = path.join(root, 'scripts/templates/SmeLocalAIPlugin.java.template');
const template = await fs.readFile(templatePath, 'utf8');
await fs.writeFile(path.join(packageDir, 'SmeLocalAIPlugin.java'), template.replaceAll('__PACKAGE__', packageName));

if (!activity.includes('import ' + packageName + '.SmeLocalAIPlugin;')) {
  const end = activity.indexOf(';', activity.indexOf('package ')) + 1;
  activity = activity.slice(0, end) + '\\n\\nimport ' + packageName + '.SmeLocalAIPlugin;' + activity.slice(end);
}
if (!activity.includes('registerPlugin(SmeLocalAIPlugin.class)')) {
  const registration = 'registerPlugin(SmeLocalAIPlugin.class);';
  if (activity.includes('registerPlugin(SmeBackupPlugin.class);')) {
    activity = activity.replace('registerPlugin(SmeBackupPlugin.class);', 'registerPlugin(SmeBackupPlugin.class);\\n        ' + registration);
  } else if (activity.includes('super.onCreate(savedInstanceState);')) {
    activity = activity.replace('super.onCreate(savedInstanceState);', registration + '\\n        super.onCreate(savedInstanceState);');
  } else {
    throw new Error('No se encontró un punto seguro para registrar SmeLocalAIPlugin.');
  }
}
await fs.writeFile(activityPath, activity);
console.log('Puente de almacenamiento local del modelo SME generado.');
