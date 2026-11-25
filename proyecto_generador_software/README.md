# Sistema de Inventario para Papelería

## Resumen Ejecutivo
Este sistema está diseñado para gestionar el inventario de una papelería de pequeña escala, proporcionando un control preciso del stock en tiempo real. Su objetivo principal es optimizar la gestión de existencias mediante la automatización de alertas de reposición, evitando tanto las rupturas de stock como la sobreinversión en inventario. La solución ofrece una interfaz intuitiva para el registro de productos, seguimiento de movimientos y visualización de niveles críticos, facilitando la toma de decisiones operativas diarias.

## Módulos Funcionales

### 1. Gestión de Catálogo de Productos
- **Alta, Baja y Modificación:** Registro de artículos con atributos específicos (código de barras, categoría, proveedor, precio de venta y costo).
- **Clasificación:** Organización por categorías (ej. papel, escritura, oficina, arte) para facilitar la búsqueda y el análisis.
- **Unidades de Medida:** Soporte para unidades de venta (pieza, caja, resma) y unidades de compra.

### 2. Control de Stock
- **Movimientos de Inventario:** Registro de entradas (compras/abastecimiento) y salidas (ventas/devoluciones).
- **Ajustes de Inventario:** Funcionalidad para corregir discrepancias físicas mediante auditorías periódicas.
- **Historial de Transacciones:** Trazabilidad completa de cada movimiento asociado a un producto, usuario y fecha.

### 3. Alertas de Reposición
- **Niveles de Stock Mínimo:** Configuración de umbrales críticos por producto.
- **Notificaciones Automáticas:** Generación de alertas visuales y/o por correo electrónico cuando el stock disponible alcanza o cae por debajo del nivel mínimo definido.
- **Lista de Sugerencias de Compra:** Generación automática de una lista de productos a reabastecer con la cantidad sugerida para alcanzar el stock óptimo.

### 4. Reportes y Dashboard
- **Panel de Control:** Vista general del estado del inventario, productos críticos y valor total del stock.
- **Reportes de Movimiento:** Exportación de datos de entradas y salidas para análisis financiero.
- **Análisis de Rotación:** Identificación de productos de alta y baja rotación para optimizar la compra.

## Pasos de Puesta en Marcha

1. **Preparación del Entorno**
   - Instalar las dependencias del sistema operativo requeridas (ej. Node.js, Python, o el runtime específico de la aplicación).
   - Configurar la base de datos (ej. MySQL, PostgreSQL o SQLite) y ejecutar los scripts de migración para crear la estructura de tablas.

2. **Configuración Inicial**
   - Acceder al panel de administración inicial.
   - Crear las cuentas de usuario con los roles apropiados (Administrador, Vendedor).
   - Definir las categorías de productos principales de la papelería.

3. **Carga de Inventario Inicial**
   - Importar el catálogo de productos existente (vía CSV o entrada manual).
   - Registrar el stock inicial de cada artículo para sincronizar el sistema con la realidad física.
   - Establecer los niveles de stock mínimo y máximo para cada producto.

4. **Pruebas de Validación**
   - Realizar una venta de prueba para verificar la disminución del stock.
   - Simular una entrada de mercancía para validar la actualización del inventario.
   - Forzar una situación de stock bajo para confirmar la generación de la alerta de reposición.

5. **Despliegue en Producción**
   - Configurar las credenciales de envío de correos para las alert