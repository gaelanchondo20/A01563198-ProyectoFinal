# Sistema IoT de alerta de emergencias para adultos mayores

Proyecto final de Implementación del Internet de las Cosas (TC1004B). El sistema avisa a un familiar o cuidador cuando un adulto mayor podría haber sufrido una caída o necesita ayuda. Un ESP32 detecta impactos con un sensor de vibración SW-420 y recibe la señal de un botón inalámbrico de emergencia Steren (433 MHz). Por cada evento, manda una notificación al celular mediante la app ntfy y lo registra en un servicio web hecho con Flask y SQLite. Un panel web muestra los eventos y tres indicadores en tiempo real.

En la carpeta `esp32/Steren_ESP32` está el programa del microcontrolador (`Steren_ESP32.ino`). En la raíz del repositorio están el servicio web (`api_boton.py`), la página del panel web (`panel.html`), el script que crea la base de datos (`setup_boton.py`) y la base de datos `boton.db`.

## Hardware

El receptor de 433 MHz se alimenta del pin VIN del ESP32 y comparte tierra con él. Su salida DATA entrega 5 V y el ESP32 solo acepta 3.3 V, por eso pasa por un divisor de voltaje de tres resistencias de 5.6 kΩ: una entre DATA y el punto medio, y dos en serie entre el punto medio y GND. El punto medio va al pin D27. El sensor SW-420 se alimenta con 3V3 y GND del ESP32, y su salida DO va al pin D26. El LED integrado del ESP32 (D2) se usa como confirmación local.

## Cómo correr el microcontrolador

En Arduino IDE se agrega la URL de tarjetas `https://espressif.github.io/arduino-esp32/package_esp32_index.json`, se instala "esp32 by Espressif Systems", se elige la placa "ESP32 Dev Module" y se instala la librería rc-switch. El programa necesita un archivo `certificado.h` en su misma carpeta, con los certificados raíz de Let's Encrypt, para conectarse por HTTPS a ntfy. Se genera descargando `isrgrootx1.pem` e `isrg-root-x2.pem` de letsencrypt.org y guardándolos juntos dentro de una variable `ROOT_CA`.

Antes de subir el programa hay que escribir al inicio del archivo el nombre y la contraseña de una red Wi-Fi de 2.4 GHz, el tema de ntfy al que está suscrito el celular y la URL pública del servicio web. Al encender, el ESP32 se conecta a Wi-Fi, sincroniza la hora y parpadea tres veces cuando está listo. Para evitar falsas alarmas, agrupa las señales repetidas del botón en un solo aviso y espera 10 segundos entre avisos de vibración. Si la notificación falla, la reintenta hasta tres veces.

## Cómo correr el servicio web

El servicio se ejecuta en GitHub Codespaces. En la raíz del repositorio se instala Flask con `pip install flask`, se crea la base de datos una sola vez con `python3 setup_boton.py` y se corre el servicio con `python3 api_boton.py`, que levanta el servidor en el puerto 5004. Para que el ESP32 pueda enviarle datos, el puerto debe ser público. Esto se hace en otra terminal con `gh codespace ports visibility 5004:public -c $CODESPACE_NAME`, y hay que repetirlo cada vez que se reinicia el Codespace.

El servicio expone un CRUD completo sobre los eventos, y todas las respuestas son JSON. El ESP32 crea eventos con `POST /eventos`. Se consultan con `GET /eventos`, `GET /eventos/<id>` y `GET /eventos/tipo/<tipo>`, que filtra por botón o vibración con una consulta `WHERE`. El cuidador marca una alerta como atendida y le agrega una nota con `PUT /eventos/<id>`, y la elimina con `DELETE /eventos/<id>`. La ruta `GET /eventos/indicadores` entrega los indicadores que usa el panel.

## Aplicación web y tablero

El panel se abre en `https://<nombre-del-codespace>-5004.app.github.dev/panel` y se actualiza solo cada dos segundos. Muestra tres indicadores: las alertas que nadie ha atendido, los eventos de la última hora (con una gráfica de eventos por hora del día) y el porcentaje de notificaciones que sí llegaron al celular. Debajo está el registro de eventos, desde donde el cuidador puede atender, reabrir o borrar cada alerta.

## Modelo de la base de datos

La base de datos SQLite tiene una tabla llamada `eventos`. Cada registro guarda un `id` entero autoincremental como llave primaria y el `tipo` de evento (botón o vibración). También guarda el `dispositivo` que lo envió, el `codigo` de radiofrecuencia del botón (0 en las vibraciones), si la notificación fue entregada (`notificado`) y la fecha y hora del evento (`timestamp`). Para el seguimiento, la tabla guarda además si la alerta ya fue atendida (`atendido`), cuándo se atendió (`atendido_en`) y una `nota` opcional de quien la atendió.
