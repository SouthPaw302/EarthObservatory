# Connect another repo to NeuralMesh

The shared connection already exists in NeuralMesh: **server-side** HTTPS
`/api/connect`, using a unique project slug and a revocable token for each caller.
Start with the [pinned Stage 27 contract](https://github.com/SouthPaw302/NeuralMesh/blob/60dd9beeb01c2d9212b7c6653e3649b70606d10f/docs/STAGE27_CONNECT.md).
Use its Python or Node SDK. Do not implement another owner bridge, copy the owner
token, put a project token in browser code, or share a token among projects.
Project calls are stateless and must not read the owner's Second Brain.

GodRender also has the portable GitHub **repository job bridge** and reuses
NeuralMesh worker patterns. That bridge calls reviewed jobs in the repository
where it is installed; it is not a direct connection to the hosted NeuralMesh
project API. Keep using it for GodRender renders; use the shared SDK above when
another project needs NeuralMesh inference.

## Prove one caller before enabling others

1. Deployment owner: configure the standalone Vercel Production variable
   `NEURALMESH_PROJECT_KEY_EARTH_OBSERVATORY` with the project token digest,
   without replacing the legacy mapping or other projects' entries. Store
   the raw token only as the EarthObservatory Actions secret
   `NEURALMESH_PROJECT_TOKEN`. Do not paste it into chat, Git, an issue, or a
   Netlify frontend variable. The owner can revoke only this caller's entry.
2. Deploy the reviewed NeuralMesh main revision with that configuration. An
   unauthenticated 401 proves the route is protected; it does not prove this
   caller was provisioned. A successful authenticated health check must also
   identify stateless main and name the runner revision.
3. For a newly provisioned credential, run **EarthObservatory NeuralMesh project
   check** on main with the default `health` choice. It sends no runner job.
   Then choose `fixture` once to send a fixed synthetic conservation question.
   Alternatively run the commands below in an authorized server shell.
4. Review the result receipt for project, request ID, runner revision and run ID.
   Check the linked NeuralMesh Actions run for the supplied revision and
   accepted contributions; a human-readable answer alone does not prove a
   swarm ran. If a request was accepted but no result arrived, resume the same
   ID using its receipt; do not dispatch a new one until reconciled.
5. For another repository, use its own project slug, credential and reviewed
   fixture. Keep production visitor requests independent of this test workflow.

```sh
python -m scripts.check_neuralmesh health --receipt ./earth-health.json
python -m scripts.check_neuralmesh fixture --receipt ./earth-fixture.json
# Only when the prior submission is outstanding:
python -m scripts.check_neuralmesh resume --receipt ./earth-fixture.json
```

This fixture qualifies the connection and the returned inference on a known
answer; it **does not** validate an ocean model or run EarthObservatory's solver
remotely. The public Godot runner continues to compute locally. No automatic
submission, user prompt, private data or production hosting is added.

Production proof: [EarthObservatory receipt](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50444285150/job/155647687596) and [NeuralMesh runner](https://github.com/SouthPaw302/NeuralMesh/actions/runs/50444331077). The fixed production revision returned `CONSERVED` with private memory disabled. No public submission or scientific forecast was tested.
