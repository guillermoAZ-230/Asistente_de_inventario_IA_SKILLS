-- Tabla de proveedores
CREATE TABLE proveedores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    contacto TEXT,
    telefono TEXT,
    email TEXT,
    direccion TEXT,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de categorías de productos
CREATE TABLE categorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    descripcion TEXT
);

-- Tabla de productos
CREATE TABLE productos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_barras TEXT UNIQUE,
    nombre TEXT NOT NULL,
    descripcion TEXT,
    categoria_id INTEGER NOT NULL,
    proveedor_id INTEGER NOT NULL,
    precio_venta REAL NOT NULL CHECK (precio_venta >= 0),
    precio_costo REAL NOT NULL CHECK (precio_costo >= 0),
    stock_actual INTEGER NOT NULL DEFAULT 0 CHECK (stock_actual >= 0),
    stock_minimo INTEGER NOT NULL DEFAULT 0 CHECK (stock_minimo >= 0),
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE CASCADE,
    FOREIGN KEY (proveedor_id) REFERENCES proveedores(id) ON DELETE CASCADE
);

-- Tabla de movimientos de stock (entradas y salidas)
CREATE TABLE movimientos_stock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    producto_id INTEGER NOT NULL,
    tipo_movimiento TEXT NOT NULL CHECK (tipo_movimiento IN ('ENTRADA', 'SALIDA', 'AJUSTE')),
    cantidad INTEGER NOT NULL,
    motivo TEXT,
    usuario TEXT,
    fecha_movimiento TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE
);

-- Tabla de alertas de reposición
CREATE TABLE alertas_reposicion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    producto_id INTEGER NOT NULL,
    tipo_alerta TEXT NOT NULL CHECK (tipo_alerta IN ('STOCK_BAJO', 'STOCK_AGOTADO')),
    stock_actual INTEGER NOT NULL,
    stock_minimo INTEGER NOT NULL,
    estado TEXT NOT NULL DEFAULT 'PENDIENTE' CHECK (estado IN ('PENDIENTE', 'REPOSICIONADO', 'IGNORADO')),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resuelto_en TIMESTAMP,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE
);

-- Índice para mejorar la búsqueda por código de barras
CREATE INDEX idx_productos_codigo_barras ON productos(codigo_barras);

-- Índice para mejorar la búsqueda por categoría
CREATE INDEX idx_productos_categoria ON productos(categoria_id);

-- Índice para mejorar la búsqueda por proveedor
CREATE INDEX idx_productos_proveedor ON productos(proveedor_id);

-- Índice para mejorar la búsqueda de movimientos por producto
CREATE INDEX idx_movimientos_producto ON movimientos_stock(producto_id);

-- Índice para mejorar la búsqueda de alertas pendientes
CREATE INDEX idx_alertas_estado ON alertas_reposicion(estado);