FROM jwilder/nginx-proxy:1.6

COPY conf/latte.ddns.net_location /etc/nginx/vhost.d/

RUN { \
      echo 'client_max_body_size 10m;'; \
    } > /etc/nginx/conf.d/custom.conf