// Which design this build draws. `M2_DESIGN=overhaul` makes the frontend-overhaul test build
// (into dist-overhaul/, see astro.config.mjs); anything else is the classic site. Read at build
// time only.
export const DESIGN: 'overhaul' | 'classic' = process.env.M2_DESIGN === 'overhaul' ? 'overhaul' : 'classic';
export const overhaul = DESIGN === 'overhaul';
