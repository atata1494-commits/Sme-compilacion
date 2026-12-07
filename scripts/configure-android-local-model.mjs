import fs from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const javaRoot = path.join(root, 'android/app/src/main/java');
const templatePath = path.join(root, 'scripts/templates/SmeLocalModelPlugin.java.template');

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
const match = activity.match(/^\s*package\s+([A-Za-z0-9_.]+)\s*;/m);
if (!match) throw new Error('No se pudo determinar el paquete Android.');
const packageName = match[1];
const packageDir = path.join(javaRoot, ...packageName.split('.'));
await fs.mkdir(packageDir, { recursive: true });
const template = await fs.readFile(templatePath, 'utf8');
await fs.writeFile(path.join(packageDir, 'SmeLocalModelPlugin.java'), template.replaceAll('__PACKAGE__', packageName));

const packageEnd = activity.indexOf(';', activity.indexOf('package ')) + 1;
if (packageEnd <= 0 || !activity.includes('class MainActivity')) throw new Error('MainActivity.java no tiene la estructura esperada.');
const importLine = 'import ' + packageName + '.SmeLocalModelPlugin;';
if (!activity.includes(importLine)) activity = activity.slice(0, packageEnd) + '\n\n' + importLine + activity.slice(packageEnd);
const onCreate = activity.match(/public void onCreate\(Bundle savedInstanceState\)\s*\{/);
if (!onCreate) throw new Error('No se encontró onCreate(Bundle) en MainActivity.java.');
if (!activity.includes('registerPlugin(SmeLocalModelPlugin.class)')) {
  activity = activity.replace(onCreate[0], onCreate[0] + '\n        registerPlugin(SmeLocalModelPlugin.class);');
}
if (!activity.includes('import android.os.Bundle;')) {
  activity = activity.slice(0, packageEnd) + '\n\nimport android.os.Bundle;' + activity.slice(packageEnd);
}
await fs.writeFile(activityPath, activity);
console.log('Plugin de descarga/verificación del modelo local generado; inferencia nativa aún no conectada.');
