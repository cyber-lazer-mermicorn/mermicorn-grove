# Mermicorn Grove

**Canonical constellation registry, architecture, status, and integration map** for Cyber Lazer Mermicorn / Cherry.

> Deals · Design · Games · Collectibles · Commerce · AI

Cherry researches opportunities, creates visual concepts, and turns scattered information into market-ready products and recommendations.

## What this repo is

Control plane and public map of the Grove. It does **not** own product code — each vertical stays independently useful.

## What exists today

- Multi-repo constellation (48 public, 56 owned/visible total in the authenticated 2026-12-12 inventory; not a maturity score)
- Shared contract: `mermicorn.repo.yaml`
- Status board: [STATUS.md](STATUS.md)
- [Inventory validation](docs/INVENTORY_VALIDATION.md): validate a private authenticated capture across the full estate; distinguish invalid and unavailable manifests.
- Cross-linked library of core projects (below)
- Live control surface: [command-board](https://github.com/cyber-lazer-mermicorn/command-board)
- Evidence portfolio: [tower-of-babel](https://github.com/cyber-lazer-mermicorn/tower-of-babel)

## What it does not claim

- Not a product UI by itself
- Private repos (`mermicorn-memory`, `mermicorn-private-ops`, `mermicorn-control-plane`, `cherry-rental-engine`, etc.) are not public
- Counts change; prefer ranges over fixed “N repos” slogans

## Core constellation library

### Identity & command

| Repository | Visibility |
|------------|------------|
| [cyber-lazer-mermicorn](https://github.com/cyber-lazer-mermicorn/cyber-lazer-mermicorn) | Public |
| [mermicorn-grove](https://github.com/cyber-lazer-mermicorn/mermicorn-grove) (this) | Public |
| [command-board](https://github.com/cyber-lazer-mermicorn/command-board) | Public |
| [constellation-map](https://github.com/cyber-lazer-mermicorn/constellation-map) | Public |
| [tower-of-babel](https://github.com/cyber-lazer-mermicorn/tower-of-babel) | Public |

### Shared operating core

| Repository | Visibility |
|------------|------------|
| [mermicorn-mega-boot](https://github.com/cyber-lazer-mermicorn/mermicorn-mega-boot) | Public |
| [mermicorn-memory](https://github.com/cyber-lazer-mermicorn/mermicorn-memory) | Private |
| [mermicorn-graphic-ai](https://github.com/cyber-lazer-mermicorn/mermicorn-graphic-ai) | Public |
| [mermicorn-commerce-ai](https://github.com/cyber-lazer-mermicorn/mermicorn-commerce-ai) | Public |
| [mermicorn-private-ops](https://github.com/cyber-lazer-mermicorn/mermicorn-private-ops) | Private |
| [mermicorn-control-plane](https://github.com/cyber-lazer-mermicorn/mermicorn-control-plane) | Private |

### Commerce & verticals

| Repository | Visibility |
|------------|------------|
| [cherry-ravewear-studio](https://github.com/cyber-lazer-mermicorn/cherry-ravewear-studio) | Public |
| [cherry-travel-deal-lab](https://github.com/cyber-lazer-mermicorn/cherry-travel-deal-lab) | Public |
| [cherry-numismatic-auction-lab](https://github.com/cyber-lazer-mermicorn/cherry-numismatic-auction-lab) | Public |
| [cherry-auto-matchmaker](https://github.com/cyber-lazer-mermicorn/cherry-auto-matchmaker) | Public |
| [cherry-rift-lab](https://github.com/cyber-lazer-mermicorn/cherry-rift-lab) | Public |
| [cherry-chance-game-lab](https://github.com/cyber-lazer-mermicorn/cherry-chance-game-lab) | Public |
| [cherry-operator-apprenticeship](https://github.com/cyber-lazer-mermicorn/cherry-operator-apprenticeship) | Public |
| [cherry-rental-engine](https://github.com/cyber-lazer-mermicorn/cherry-rental-engine) | Private |
| [cherry-portfolio](https://github.com/cyber-lazer-mermicorn/cherry-portfolio) | Public |

Additional AI infrastructure and showcase repos exist under the same owner (gateway, observability, MCP hub, vendor showcases, etc.). See GitHub profile for the full list.

## Core loop

```text
Discover → Compare → Verify → Design → Package → Sell → Learn
```

## Design rule

Keep systems simple for Cherry: clear next actions, strong visuals, automation behind the scenes, progressive technical depth.

Feel: *“I know what to do next, and the machine helps me do it well.”*

---

*© Cherry. Original designs, branding, written materials, and commercial concepts are all rights reserved unless otherwise stated.*
