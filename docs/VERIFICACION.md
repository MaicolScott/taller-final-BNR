# Auditoría local del Taller 5

Docker Compose levantó los cuatro servicios. FastAPI y Nginx escuchan en loopback en 8000 y 8080 respectivamente. MongoDB y Redis quedan dentro de Docker.

Pasaron las nueve pruebas unitarias del backend, la prueba de render en Node y la integración con MongoDB, Redis y Nginx reales. La integración verificó persistencia, agregación, TTL, lectura desde Redis, invalidación, alertas y rechazo de nivel inválido.

En Edge, once POST sintéticos dieron diez puntos y diez filas visibles. La temperatura cambió de 29,00 a 38,00 sin recargar. El promedio horario incluyó las once mediciones. Una temperatura con tres decimales devolvió 422.

Pendientes para la presentación: comprobar el firmware, el intervalo real de diez segundos y el POST HTTPS desde el dispositivo del profesor. Para iniciar el sistema y el túnel autorizado, seguir las secciones 3 y 6 del README.
