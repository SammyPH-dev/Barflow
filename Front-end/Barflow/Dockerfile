# author: Jason

# starts a build stage using Node.js 22 on Alpine Linux, and names the stage build
FROM node:22-alpine AS build

# sets /app as the working directory
WORKDIR /app

# copies packages.json and package-lock.json from the Docker build context into /app
COPY package*.json ./

# installs the exact dependencies listed in the lockfile. This includes the developpment dependencies needed to build the app
RUN npm ci

# copies the rest of the frontend source files into /app
COPY . .

# defines a build-time argument for the API URL. its default is empty, so the built frontend uses relative /api/... URLs
ARG VITE_API_GATEWAY_URL=

# makes the argument available as an environment variable during the build. Vite reads it when bundling the frontend
ENV VITE_API_GATEWAY_URL=${VITE_API_GATEWAY_URL}

# runs the package's build script, which type-checks and bundles the app into /app/dist
RUN npm run build

# starts a separate stage using Nginx. Node.js and the build tools aren't included in the running frontend container.
FROM nginx:alpine

# installs your Nginx configuration, including the rules for serving the frontend and forwarding /api/ request
COPY nginx.conf /etc/nginx/conf.d/default.conf

# copies the built frontend files from the build stage into the directory Nginx serves
COPY --from=build /app/dist /usr/share/nginx/html

# container listens on port 80. It doesn't publish the port to the local machine, compose does that with ports.
EXPOSE 80

# start Nginx in the foreground so it stays attached as the container's main process
CMD ["nginx", "-g", "daemon off;"]

