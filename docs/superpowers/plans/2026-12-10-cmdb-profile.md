# Shared CMDB profile implementation plan

**Goal:** One private CMDB policy file for the combined Desktop package and native STDIO, with offline validation and unchanged legacy inputs.

**Constraints:** Explicit read, identity, schema, catalog and write permissions. Existing opt-ins, credentials, approvals and journal locations stay independent. A selected profile replaces CMDB allowlists for its target and never unions them with legacy inputs. Examples are synthetic.

1. Add a strict, versioned model and a bounded private-file loader. Test duplicate keys, invalid permissions and target binding. Add `kix-cmdb check-profile`.
2. Connect separate projections to native settings and the combined Desktop package. Test both entry points, fail-closed behavior, catalog separation and legacy compatibility.
3. Document the two startup paths. Run local lint, coverage, builds, installed STDIO and package checks. Record Linux operator acceptance separately.
