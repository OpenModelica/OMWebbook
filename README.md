# OMWebbook
An OpenModelica interactive notebook online

Requirements 

1) docker, To install docker see https://docs.docker.com/engine/installation/

To build OMWebbook

```bash
git clone https://github.com/OpenModelica/OMWebbook.git
cd OMWebbook
docker build -t omwebbook .
```

After building the image omwebbook, we are now ready to run the OMWebbook

To use it, run: 

```bash
docker run -d -p 80:80 omwebbook
```

This serves OMWebbook over plain HTTP on port 80.

To serve it over HTTPS on a public server, give the domain name in
`SITE_ADDRESS`. Caddy then gets a certificate from Let's Encrypt, renews it,
and redirects HTTP to HTTPS. The DNS name must point to the server and ports
80 and 443 must be open:

```bash
docker run -d \
  --name omwebbook \
  --restart always \
  -p 80:80 -p 443:443 \
  -v caddy_data:/data \
  -e SITE_ADDRESS=omwebbook.openmodelica.org \
  omwebbook
```

Always use the same `caddy_data` volume. It keeps the certificate when the
container is replaced; without it, each new container requests a new
certificate and Let's Encrypt allows only a few per week for one domain.

On some servers, containers on the Docker network cannot connect to the
internet. The build then stops with "Temporary failure resolving", and Caddy
cannot get or renew the certificate. This is the case on the server of
omwebbook.openmodelica.org. Use the network of the host for the build and for
the container:

```bash
docker build --network=host -t omwebbook .
```

```bash
docker run -d \
  --name omwebbook \
  --restart always \
  --network host \
  -v caddy_data:/data \
  -e SITE_ADDRESS=omwebbook.openmodelica.org \
  omwebbook
```

The `-p` options are not necessary with `--network host`. Port 5000 (gunicorn)
is then also open on the host, so block it in the firewall. The server must be
able to connect to `acme-v02.api.letsencrypt.org` on port 443.
