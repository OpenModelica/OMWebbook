# OMWebbook
An OpenModelica interactive notebook online

Requirements 

1) docker, To install docker see https://docs.docker.com/engine/installation/

To build OMWebbook

 1) clone the project
 2) cd OMWebbook
 3) docker build -t omwebbook .
After building the image omwebbook, we are now ready to run the OMWeb

To use it, run: 

>> docker run -d -p 80:80 omwebbook

This serves OMWebbook over plain HTTP on port 80.

To serve it over HTTPS on a public server, give the domain name in
`SITE_ADDRESS`. Caddy then gets a certificate from Let's Encrypt, renews it,
and redirects HTTP to HTTPS. The DNS name must point to the server and ports
80 and 443 must be open:

>> docker run -d --name omwebbook --restart always -p 80:80 -p 443:443 -v caddy_data:/data -e SITE_ADDRESS=omwebbook.openmodelica.org omwebbook

Always use the same `caddy_data` volume. It keeps the certificate when the
container is replaced; without it, each new container requests a new
certificate and Let's Encrypt allows only a few per week for one domain.
