#!/usr/bin/env node
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const DEFAULT_INPUT = new URL('../input.json', import.meta.url);
const ENDPOINT = 'https://api.apify.com/v2/acts/deepmine~youtube-scraper/run-sync-get-dataset-items';

export async function runActor(payload, token, fetchImpl = fetch) {
  const response = await fetchImpl(ENDPOINT, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify(payload),
    redirect: 'error',
    signal: AbortSignal.timeout(310_000),
  });
  if (!response.ok) throw new Error(`Apify returned HTTP ${response.status}`);
  const items = await response.json();
  if (!Array.isArray(items)) throw new Error('Apify did not return a dataset array');
  return items;
}

async function main(args) {
  const usage = 'Usage: node examples/node/run.mjs [--dry-run] [input.json]';
  if (args[0] === '--help' && args.length === 1) {
    console.log(usage);
    return;
  }
  const dryRun = args[0] === '--dry-run';
  const paths = dryRun ? args.slice(1) : args;
  if (paths.length > 1 || paths[0]?.startsWith('-')) throw new Error(usage);
  const payload = JSON.parse(await readFile(paths[0] ?? DEFAULT_INPUT, 'utf8'));
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    throw new Error('Actor input must be a JSON object');
  }
  if (dryRun) {
    console.log(JSON.stringify(payload, null, 2));
    return;
  }
  const token = process.env.APIFY_TOKEN;
  if (!token) throw new Error('Set APIFY_TOKEN to run the Actor');
  console.log(JSON.stringify(await runActor(payload, token), null, 2));
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).catch(error => {
    console.error(`Run failed: ${error.message}`);
    process.exitCode = 1;
  });
}
