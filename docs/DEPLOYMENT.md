# Public deployment architecture

Target: Netlify, production branch main, publish directory web. The static status scaffold is intentionally not the weather application. No site created or claimed. Candidate name earthobservatory.netlify.app subject to availability. Confirm public project visibility after first production deploy (team defaults can be private). No Vercel dependency.

Netlify serves interface, small versioned manifests, tiles and bounded request APIs as needed. Persistent storage and science workers remain independent. Do not put full weather archives or secrets into Netlify's published directory. Long jobs run asynchronously on authorized CPU workers; GitHub Actions is a qualification environment, not a perpetual live worker or durable store. Use external object storage for licensed tiles, chunked arrays and immutable manifests with freshness and digest metadata. Scope Drive checkpoints to project only; no credentials in Git or browser. No new paid resources approved.

Netlify default function limits documented 2026-12-17: synchronous 60s, scheduled 30s, background 15min, buffered payload 6MB, streamed response 20MB. These are not an entitlement guarantee. Avoid routing bulk science through functions. Use content-addressed assets and no-cache freshness metadata. Validate CORS, range and cache behavior for chosen data provider.

Import at https://app.netlify.com/start ; select GitHub and EarthObservatory, branch main; configuration in netlify.toml. Do not enable access protection for the public science UI. Keep admin operations separately authenticated. Deployment deferred to explicit approval or Step 20.

References:
- https://docs.netlify.com/manage/security/secure-access-to-sites/project-visibility/
- https://docs.netlify.com/build/functions/configuration/
- https://docs.netlify.com/build/configure-builds/file-based-configuration/
