# .github

Public profile and community health files for the HyppeSocial GitHub organization.

- `profile/README.md`: what visitors see at [github.com/HyppeSocial](https://github.com/HyppeSocial).
- `scripts/art.py`: draws the animated SVGs in `profile/assets/`. Plain Python, no dependencies.
- `.github/workflows/update-profile.yml`: refreshes the repository counts every day.

To redraw after editing a text or color:

```bash
python scripts/art.py
```
