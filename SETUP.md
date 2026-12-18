# Install your GitHub profile

1. Create a **public** GitHub repository named exactly `Yuvii2109` (same spelling and capitalization as your username).
2. Upload every item in this folder to the repository root. Keep the `.github/workflows/snake.yml` path and `assets/hero.svg` path intact.
3. Commit to the default branch (`main`).
4. Open **Actions** in the repository and run **Generate contribution snake** once using **Run workflow**. The workflow publishes the snake SVGs to an `output` branch. It will then refresh daily and on pushes to `main`.
5. Open `https://github.com/Yuvii2109` and refresh. GitHub will display the profile README.

## Notes

- The snake animation appears after the first successful workflow run.
- GitHub statistics, streak and skill icons are served by external endpoints. Their availability and rate limits are outside this repository's control.
- The contact badge points to your portfolio rather than exposing an email address in the README.
- Check GitHub repository **Settings → Actions → General → Workflow permissions** if the workflow cannot publish the `output` branch. The repository workflow needs `GITHUB_TOKEN` content-write permission, already requested in the YAML above.
