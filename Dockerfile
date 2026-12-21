# PropStory UI — static site (web/) served by nginx, as a non-root user.
# The precomputed GDEX cells in web/data are baked into the image.
FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY web/ /usr/share/nginx/html/

EXPOSE 8080
