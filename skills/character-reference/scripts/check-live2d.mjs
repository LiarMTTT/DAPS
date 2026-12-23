#!/usr/bin/env node
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {main} from '../../daps-live2d/scripts/check-live2d.mjs';
export * from '../../daps-live2d/scripts/check-live2d.mjs';
if (process.argv[1] && path.relative(fileURLToPath(import.meta.url),path.resolve(process.argv[1]))==='') await main();
