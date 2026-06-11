FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
# Static files mounted via docker-compose volume (./frontend -> /usr/share/nginx/html)
# Không COPY ở đây để luôn dùng source folder frontend/ làm nguồn thật
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
