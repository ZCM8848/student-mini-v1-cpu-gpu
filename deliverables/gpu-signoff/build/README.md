# GPU Final Physical Signoff Build (`deliverables/gpu-signoff/build/`)

- All signoff deliverables verified by `SIGNOFF_MANIFEST.sha256` are tracked in Git / Git LFS, **except** the raw `post_signoff_final.odb` (2.54 GiB / 2,724,522,000+ bytes), which exceeds GitHub's 2 GB per-file LFS limit.
- Instead, `post_signoff_final.odb.gz` is stored in Git LFS (470 MB). On a fresh clone, restore the bit-exact `.odb` and verify the entire GPU signoff manifest with:

```bash
cd deliverables/gpu-signoff
gzip -dk build/post_signoff_final.odb.gz
sha256sum -c build/SIGNOFF_MANIFEST.sha256
```
