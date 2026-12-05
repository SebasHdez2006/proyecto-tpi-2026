# Guía Completa de Prueba: Red VPN SoftEther (vpn-ues.vpnazure.net)  

| Para esta prueba respetaremos los números de grupo asignados 1 a 8, los hub al final quedaron como HUB\_GRUPO1 a HUB\_GRUPO8 Al ingresar a [http\://vpn-ues.softether.net/](http://vpn-ues.softether.net/) , les mostrara advertencia no seguro(dan ir al sitio y debe cargar la pagina de apache), en ese servidor: [vpn-ues.softether.net](http://vpn-ues.softether.net) esta instalado softether net server. Pero para la prueba van a usar el nombre alternativo [vpn-ues.vpnazure.net/](http://vpn-ues.vpnazure.net/) o pueden usar la ip publica asignada que es: 140.84.162.54  Mientras esperamos al resto de estudiantes, pueden hacer una prueba de conexion al server en un hub aislado: nombre hub: VPNTests  (usuario y clave del hub de pruebas: ver `secrets/credenciales.md` §2 — no van en el repo) |
| :---- |

Esta guía contiene las instrucciones paso a paso para configurar, administrar y probar el enrutamiento entre los 7 grupos de trabajo y el Hub Docente sobre la red 10.77.0.0/16, manteniendo intacto el acceso a internet local de cada participante.

# **Mapa de Red de la Prueba (10.77.0.0/16)**

| Virtual Hub | Subred Asignada | IP Gateway (L3 Switch) | IP SecureNAT | Rango DHCP (Estudiantes) | Integrantes |
| :---- | :---- | :---- | :---- | :---- | :---- |
| HUB\_DOCENTE | 10.77.0.0/24 | 10.77.0.1 | 10.77.0.254 | 10.77.0.100 – .200 | Profesor (Evaluación / Pruebas) |
| HUB\_GRUPO1 | 10.77.1.0/24 | 10.77.1.1 | 10.77.1.254 | 10.77.1.100 – .200 | 4 estudiantes (incl. Coord.) |
| HUB\_GRUPO2 | 10.77.2.0/24 | 10.77.2.1 | 10.77.2.254 | 10.77.2.100 – .200 | 4 estudiantes (incl. Coord.) |
| HUB\_GRUPO3 | 10.77.3.0/24 | 10.77.3.1 | 10.77.3.254 | 10.77.3.100 – .200 | 4 estudiantes (incl. Coord.) |
| HUB\_GRUPO4 | 10.77.4.0/24 | 10.77.4.1 | 10.77.4.254 | 10.77.4.100 – .200 | 4 estudiantes (incl. Coord.) |
| HUB\_GRUPO5 | 10.77.5.0/24 | 10.77.5.1 | 10.77.5.254 | 10.77.5.100 – .200 | 4 estudiantes (incl. Coord.) |
| HUB\_GRUPO6 | 10.77.6.0/24 | 10.77.6.1 | 10.77.6.254 | 10.77.6.100 – .200 | 4 estudiantes (incl. Coord.) |
| HUB\_GRUPO7 | 10.77.7.0/24 | 10.77.7.1 | 10.77.7.254 | 10.77.7.100 – .200 | 4 estudiantes (incl. Coord.) |
| HUB\_GRUPO8 | 10.77.8.0/24 | 10.77.8.1 | 10.77.8.254 | 10.77.8.100 – .200 | 4 estudiantes (incl. Coord.) |

Cómo se interconectan los hubs (Layer 3 Switch del servidor SoftEther):

```mermaid
flowchart TB
    DOC["HUB_DOCENTE<br/>10.77.0.0/24 · DHCP .100–.200"]
    subgraph grupos["Hubs de grupo — /24 cada uno"]
        G1["GRUPO1 · 10.77.1.x"] --- G2["GRUPO2 · 10.77.2.x"] --- G3["GRUPO3 · 10.77.3.x"] --- G4["GRUPO4 · 10.77.4.x"]
        G5["GRUPO5 · 10.77.5.x"] --- G6["GRUPO6 · 10.77.6.x"] --- G7["GRUPO7 · 10.77.7.x"] --- G8["GRUPO8 · 10.77.8.x"]
    end
    L3["Layer 3 Switch del servidor<br/>enruta entre /24"]
    DOC --> L3
    grupos --> L3
    L3 -->|"SecureNAT + DHCP por hub"| grupos
```

# **Parte 1: Guía para el Propietario del Servidor (Docente)**

Abre SoftEther VPN Server Manager conectado como administrador global a vpn-ues.vpnazure.net (puerto 443\) y ejecuta estos 3 bloques:

## **1\. Crear los 8 Virtual Hubs y delegar contraseñas**

1. Haz clic en Create a Virtual Hub y crea los 8 Hubs exactos de la tabla: HUB\_DOCENTE y desde HUB\_GRUPO1 hasta HUB\_GRUPO8.  
2. Selecciona HUB\_GRUPO1, haz clic en Manage Virtual Hub y luego en Virtual Hub Properties (abajo a la izquierda).  
3. En Set Administrator Password, asigna una contraseña exclusiva para el coordinador de ese grupo y guárdala.  
4. Repite el proceso para HUB\_GRUPO2 hasta HUB\_GRUPO7. (Nota: No necesita crear usuarios en Manage Users para que los coordinadores administren su Hub; solo necesitan el nombre del Hub y esta contraseña).  
5. Para HUB\_DOCENTE, entra a Manage Users y crea tu propio usuario docente para conectarte como cliente.

## **2\. Configurar DHCP y Enrutamiento (SecureNAT) en cada Hub**

Para que los estudiantes reciban IP del 100 al 200 y puedan ver a los otros grupos sin usar internet por la VPN, entra a cada uno de los 8 Hubs y realiza lo siguiente:

6. Haz clic en Virtual NAT and Virtual DHCP Server (SecureNAT) y presiona Enable SecureNAT.  
7. Haz clic en SecureNAT Configuration y llena los campos cambiando la X por el número de Hub (0 para docente, 1 al 7 para los grupos):

* Virtual Host's Network Interface: IP Address 10.77.X.254 \| Subnet Mask 255.255.255.0.  
* Virtual DHCP Server: Marca Use Virtual DHCP Server Function.  
* Distribute IP Address Range: 10.77.X.100 to 10.77.X.200 (Subnet Mask 255.255.255.0).  
* Default Gateway Address: Déjalo totalmente en blanco (vital para no quitarles internet).  
* DNS Server Address 1 y 2: Déjalos totalmente en blanco.  
* Edit the static routing table to push: Haz clic en el botón inferior y pega la línea: 10.77.0.0/255.255.0.0/10.77.X.1 (cambiando X por el número del Hub).  
8. Guarda con OK.

## **3\. Interconectar todos los Hubs con Layer 3 Switch**

9. Regresa a la pantalla principal del servidor y haz clic en Layer 3 Switch Setting.  
10. Haz clic en Add, ponle de nombre L3\_PROYECTO\_UES y presiona OK.  
11. Selecciona L3\_PROYECTO\_UES y haz clic en Edit Virtual Interfaces.  
12. Agrega las 8 interfaces virtuales (una por cada Hub): HUB\_DOCENTE \-\> 10.77.0.1, HUB\_GRUPO1 \-\> 10.77.1.1, y así hasta HUB\_GRUPO7 \-\> 10.77.7.1 (todas con máscara 255.255.255.0).  
13. Cierra la ventana y haz clic en Start para encender el Layer 3 Switch. (Asegúrate de no tener Access Lists restrictivas activas durante esta prueba inicial).

# **Parte 2: Guía para los Coordinadores de Grupo**

Entrega estas instrucciones a los 8 coordinadores junto con el Nombre de su Hub (HUB\_GRUPOX) y su Contraseña de Administrador de Hub:

## **1\. Entrar a administrar su Hub**

14. Descarga e instala SoftEther VPN Server Manager for Windows desde el portal oficial de SoftEther.  
15. Abre el programa, haz clic en New Setting y llena los datos: Setting Name (Admin Grupo X), Host Name ([vpn-ues.vpnazure.net](http://vpn-ues.vpnazure.net) ), Port Number (443), Virtual Hub Name (HUB\_GRUPOX) y Password (la clave entregada por el profesor).  
16. Haz clic en OK y luego en Connect.

## **2\. Crear los usuarios de sus integrantes (incluido el coordinador)**

17. Una vez dentro, haz clic en el botón Manage Users.  
18. Haz clic en New para crear cada cuenta (4 usuarios en el Grupo 1; 4 usuarios en los Grupos 2 al 8, incluyéndote a ti mismo para poder conectarte como cliente VPN): usa formato estándar (ej. g1\_juan), deja Password Authentication y asigna una clave.  
19. Regla estricta: No modifiquen la configuración de SecureNAT ni los rangos IP del Hub.

# **Parte 3: Guía para Todos los Estudiantes (Conexión y Prueba Web)**

Todos los integrantes (incluidos los coordinadores cuando trabajen como clientes) deben realizar estos pasos para la prueba:

## **1\. Conectarse a la VPN**

20. Descarga e instala SoftEther VPN Client desde el portal oficial de SoftEther.  
21. Abre el programa, ve al menú superior Virtual Adapter \> New Virtual Network Adapter y créala con el nombre por defecto (VPN).  
22. Haz doble clic en Add VPN Connection y configura: Setting Name (VPN UES), Host Name (vpn-ues.vpnazure.net), Port Number (443), Virtual Hub Name (HUB\_GRUPOX), User Name y Password.  
23. Haz doble clic en VPN UES para conectar. Verifica que te asigne una IP en el rango 10.77.X.100 \- 10.77.X.200.

## **2\. Levantar su Servidor Web local y abrir el Firewall**

24. Inicia un servidor web ligero en tu PC (Nginx, Apache, IIS, Tomcat o Node.js) en el puerto 80 o 8080 con una página HTML simple que muestre tu Nombre, Grupo e IP (ej. 'Hola, soy Ana del Grupo 3 \- 10.77.3.102').  
25. Paso obligatorio en Windows/Linux: Abre el Firewall de tu sistema operativo para permitir conexiones entrantes en ese puerto (80 o 8080), ya que Windows bloquea por defecto peticiones desde otras subredes (10.77.x.x).

## **3\. Comprobar el enrutamiento entre grupos**

26. Comparte tu IP asignada por el chat del curso con tus compañeros de otros grupos.  
27. Abre tu navegador web y entra a la dirección de un compañero de otro grupo (por ejemplo, http\://10.77.1.105:8080). Si ves su página web mientras tu navegador sigue teniendo acceso normal a internet, la prueba de enrutamiento fue exitosa.