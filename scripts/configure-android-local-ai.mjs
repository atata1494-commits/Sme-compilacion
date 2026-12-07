import fs from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const cppRoot = path.join(root, 'android/app/src/main/cpp');
const sourceRoot = path.join(cppRoot, 'llama.cpp');
const gradlePath = path.join(root, 'android/app/build.gradle');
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

if (!(await fs.stat(path.join(sourceRoot, 'CMakeLists.txt')).catch(() => null))) {
  throw new Error('No se encontró el código fuente fijado de llama.cpp para Android.');
}
const activities = await walk(javaRoot);
if (activities.length !== 1) throw new Error('Se esperaba una MainActivity.java para registrar el motor local.');
const activityPath = activities[0];
let activity = await fs.readFile(activityPath, 'utf8');
const packageMatch = activity.match(/^\s*package\s+([A-Za-z0-9_.]+)\s*;/m);
if (!packageMatch) throw new Error('No se pudo determinar el paquete Android.');
const packageName = packageMatch[1];
const packagePath = packageName.replace(/\./g, '/');
const packageDir = path.join(javaRoot, ...packageName.split('.'));
await fs.mkdir(packageDir, { recursive: true });

const javaTemplate = await fs.readFile(path.join(root, 'scripts/templates/SmeLocalAiPlugin.java.template'), 'utf8');
await fs.writeFile(path.join(packageDir, 'SmeLocalAiPlugin.java'), javaTemplate.replaceAll('__PACKAGE__', packageName));

const nativeTemplate = await fs.readFile(path.join(root, 'scripts/templates/sme_local_ai.cpp.template'), 'utf8');
await fs.writeFile(path.join(cppRoot, 'sme_local_ai.cpp'), nativeTemplate.replaceAll('__PACKAGE_PATH__', packagePath.replace(/\//g, '_')));
await fs.copyFile(path.join(root, 'scripts/templates/local-ai-CMakeLists.txt.template'), path.join(cppRoot, 'CMakeLists.txt'));

const packageEnd = activity.indexOf(';', activity.indexOf('package ')) + 1;
if (!activity.includes('import ' + packageName + '.SmeLocalAiPlugin;')) {
  activity = activity.slice(0, packageEnd) + '\n\nimport ' + packageName + '.SmeLocalAiPlugin;' + activity.slice(packageEnd);
}
if (!activity.includes('registerPlugin(SmeLocalAiPlugin.class)')) {
  if (!activity.includes('import android.os.Bundle;')) {
    activity = activity.slice(0, packageEnd) + '\n\nimport android.os.Bundle;' + activity.slice(packageEnd);
  }
  const onCreateMatch = activity.match(/public\\s+void\\s+onCreate\\s*\\(\\s*Bundle\\s+([A-Za-z0-9_]+)\\s*\\)\\s*\\{/);
  if (onCreateMatch) {
    const bodyStart = onCreateMatch.index + onCreateMatch[0].length;
    activity = activity.slice(0, bodyStart) + '\\n        registerPlugin(SmeLocalAiPlugin.class);' + activity.slice(bodyStart);
  } else {
    const closing = activity.lastIndexOf('}');
    if (closing < 0) throw new Error('No se pudo insertar el registro del plugin local.');
    const method = '\\n\\n    @Override\\n    public void onCreate(Bundle savedInstanceState) {\\n        registerPlugin(SmeLocalAiPlugin.class);\\n        super.onCreate(savedInstanceState);\\n    }\\n';
    activity = activity.slice(0, closing) + method + activity.slice(closing);
  }
}
await fs.writeFile(activityPath, activity);

let gradle = await fs.readFile(gradlePath, 'utf8');
if (!gradle.includes('src/main/cpp/CMakeLists.txt')) {
  const androidBlock = gradle.match(/android\s*\{/);
  const defaultBlock = gradle.match(/defaultConfig\s*\{/);
  if (!androidBlock || !defaultBlock) throw new Error('No se encontraron los bloques android/defaultConfig de Gradle.');
  const androidInsert = androidBlock.index + androidBlock[0].length;
  gradle = gradle.slice(0, androidInsert) + '\n    ndkVersion "27.2.12479018"' + gradle.slice(androidInsert);

  const defaultInsert = gradle.indexOf('{', gradle.indexOf('defaultConfig')) + 1;
  const defaultConfig = `
        ndk { abiFilters "arm64-v8a" }
        externalNativeBuild {
            cmake {
                arguments "-DGGML_NATIVE=OFF", "-DGGML_OPENMP=OFF", "-DGGML_LLAMAFILE=OFF", "-DGGML_BACKEND_DL=OFF", "-DLLAMA_BUILD_TESTS=OFF", "-DLLAMA_BUILD_EXAMPLES=OFF", "-DLLAMA_BUILD_SERVER=OFF", "-DLLAMA_OPENSSL=OFF"
            }
        }
`;
  gradle = gradle.slice(0, defaultInsert) + defaultConfig + gradle.slice(defaultInsert);

  const buildTypes = gradle.match(/\n\s*buildTypes\s*\{/);
  const cmakeBlock = `
    externalNativeBuild {
        cmake {
            path file("src/main/cpp/CMakeLists.txt")
            version "3.22.1"
        }
    }
`;
  if (buildTypes) {
    gradle = gradle.slice(0, buildTypes.index) + cmakeBlock + gradle.slice(buildTypes.index);
  } else {
    const closing = gradle.lastIndexOf('}');
    gradle = gradle.slice(0, closing) + cmakeBlock + gradle.slice(closing);
  }
  await fs.writeFile(gradlePath, gradle);
}
console.log('Puente JNI y plugin Capacitor de IA local configurados para arm64-v8a.');
