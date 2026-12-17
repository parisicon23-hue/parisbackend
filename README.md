# Paris Bathroom & Kitchen Django backend

This service provides the catalogue, staff authentication, website content, and WhatsApp order enquiry API for the Next.js storefront.

## Deploy on Render

The Blueprint in `render.yaml` runs the Docker web service in Frankfurt. MongoDB Atlas provides the database separately. Use a replica set so checkout and order workflows can write related records in a transaction. [MongoDB transaction requirements](https://www.mongodb.com/docs/languages/python/django-mongodb/v5.2/interact-data/transactions/)

1. Create an Atlas cluster and a database user with read/write access to `pariswebsite`. Add the Render service’s outbound IP ranges to the Atlas access list. [Render and Atlas setup](https://render.com/docs/connect-to-mongodb-atlas)
2. Connect the private backend repository to Render and create a Blueprint. Enter the Atlas connection string as `MONGODB_URI` and set `DJANGO_SECRET_KEY` to a fresh random value generated with `openssl rand -hex 32`. Enter both values directly in Render. Set `MONGODB_DATABASE` if you use a different database name.
3. The pre-deploy command applies the MongoDB-specific migrations. For a free Render test service, set the web service `plan` to `free`, remove `preDeployCommand`, and set `RENDER_MIGRATE_ON_START=true`. [Render Blueprint reference](https://render.com/docs/blueprint-spec)

## Local database

The existing SQLite database remains available for local development when `MONGODB_URI` is blank. Set `MONGODB_URI` and run `python manage.py migrate --noinput` to use a separate MongoDB database. MongoDB migration files create a fresh schema in that database. Existing SQLite rows and local uploads stay in their current locations.

## Connect the storefront

1. Confirm `https://YOUR-SERVICE.onrender.com/health/` returns HTTP 200 and `/api/v1/site-settings/` returns JSON.
2. Set `BACKEND_INTERNAL_URL=https://YOUR-SERVICE.onrender.com` in the Vercel production environment for each storefront project, then redeploy it. Keep the frontend origins in `CSRF_TRUSTED_ORIGINS` and `CORS_ALLOWED_ORIGINS` if the public domains change. [Vercel environment variables](https://vercel.com/docs/environment-variables)
3. Confirm `/api/v1/site-settings/` returns JSON through the Vercel domain. On Render, open the web service shell and run `python manage.py createsuperuser` to create a production staff account. Sign in at the storefront’s `/login` page.

For persistent catalogue uploads, configure an S3-compatible bucket using `AWS_STORAGE_BUCKET_NAME`, `AWS_ACCESS_KEY_ID`, and `AWS_SECRET_ACCESS_KEY`, with `AWS_S3_ENDPOINT_URL`, `AWS_S3_REGION_NAME`, and `AWS_S3_CUSTOM_DOMAIN` as appropriate for the provider. Use temporary media on free test instances only. Set the public media hostname in Vercel as `MEDIA_PUBLIC_HOST` before enabling uploads. Use verified catalogue and business details for production.

To use Cloudinary for uploads, set `CLOUDINARY_URL` from the Cloudinary dashboard in Render and redeploy. The storefront already allows images from `res.cloudinary.com`. Upload any missing files again from the admin after switching storage.
