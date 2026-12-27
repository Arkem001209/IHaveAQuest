# Deploying

Merging to `main` runs the checks again, updates the database, asks Render to deploy that commit, and waits until the new version answers. The app runs on [Render](https://render.com) and its Postgres database on [Neon](https://neon.com), both in Singapore.

To set it up for the first time:

1. In Neon, create a project in **AWS Asia Pacific (Singapore)**. Copy its connection string with **Connection pooling** switched off.
2. In Render, choose **New > Blueprint** and pick this repository. Render reads [`render.yaml`](../render.yaml) and asks for these when it creates the service: `DATABASE_URL` (the Neon connection string) and `SETUP_CODE` (a code of at least 12 characters that you make up, needed for the first sign-up). If it doesn't ask, add both on the service's **Environment** page.
3. In the Render service, open **Settings** and copy the **Deploy Hook** address.
4. In this repository on GitHub, open **Settings > Secrets and variables > Actions** and add:
   - the secret `DATABASE_URL`, with the same Neon connection string
   - the secret `RENDER_DEPLOY_HOOK_URL`, with the deploy hook address
   - the variable `APP_URL`, with the app's public `https://` address from Render

The deploy job is skipped until `APP_URL` exists, so add it last.
