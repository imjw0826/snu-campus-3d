/**
 * Which road a doorway most naturally leads to.
 */
export class Approaches {
    __destroy_into_raw() {
        const ptr = this.__wbg_ptr;
        this.__wbg_ptr = 0;
        ApproachesFinalization.unregister(this);
        return ptr;
    }
    free() {
        const ptr = this.__destroy_into_raw();
        wasm.__wbg_approaches_free(ptr, 0);
    }
    /**
     * Score, nearest point and road index for a door at x,z facing nx,nz; empty when none.
     * @param {number} x
     * @param {number} z
     * @param {number} nx
     * @param {number} nz
     * @returns {Float64Array}
     */
    nearest(x, z, nx, nz) {
        const ret = wasm.approaches_nearest(this.__wbg_ptr, x, z, nx, nz);
        var v1 = getArrayF64FromWasm0(ret[0], ret[1]).slice();
        wasm.__wbindgen_free(ret[0], ret[1] * 8, 8);
        return v1;
    }
    /**
     * Records of [half width, road index, point count, x, z, …].
     * @param {Float64Array | number[]} data
     */
    constructor(data) {
        const ptr0 = passArrayF64ToWasm0(data, wasm.__wbindgen_malloc);
        const len0 = WASM_VECTOR_LEN;
        const ret = wasm.approaches_new(ptr0, len0);
        this.__wbg_ptr = ret;
        ApproachesFinalization.register(this, this.__wbg_ptr, this);
        return this;
    }
}
if (Symbol.dispose) Approaches.prototype[Symbol.dispose] = Approaches.prototype.free;

/**
 * Outlines on a tile grid: which one, if any, contains a point.
 */
export class Regions {
    __destroy_into_raw() {
        const ptr = this.__wbg_ptr;
        this.__wbg_ptr = 0;
        RegionsFinalization.unregister(this);
        return ptr;
    }
    free() {
        const ptr = this.__destroy_into_raw();
        wasm.__wbg_regions_free(ptr, 0);
    }
    /**
     * Number of the first outline around the point, or -1.
     * @param {number} x
     * @param {number} z
     * @returns {number}
     */
    at(x, z) {
        const ret = wasm.regions_at(this.__wbg_ptr, x, z);
        return ret;
    }
    /**
     * Records of point count followed by that many x,z pairs.
     * @param {Float64Array | number[]} data
     */
    constructor(data) {
        const ptr0 = passArrayF64ToWasm0(data, wasm.__wbindgen_malloc);
        const len0 = WASM_VECTOR_LEN;
        const ret = wasm.regions_new(ptr0, len0);
        this.__wbg_ptr = ret;
        RegionsFinalization.register(this, this.__wbg_ptr, this);
        return this;
    }
}
if (Symbol.dispose) Regions.prototype[Symbol.dispose] = Regions.prototype.free;

/**
 * Ground heights: the fine grid around campus and the wider elevation model.
 */
export class Relief {
    __destroy_into_raw() {
        const ptr = this.__wbg_ptr;
        this.__wbg_ptr = 0;
        ReliefFinalization.unregister(this);
        return ptr;
    }
    free() {
        const ptr = this.__destroy_into_raw();
        wasm.__wbg_relief_free(ptr, 0);
    }
    /**
     * @param {Float32Array | number[]} fine
     * @param {Float64Array | number[]} fine_place
     * @param {Float32Array | number[]} wide
     * @param {Float64Array | number[]} wide_place
     */
    constructor(fine, fine_place, wide, wide_place) {
        let ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3;
        try {
            ptr0 = passArrayF32ToWasm0(fine, wasm.__wbindgen_malloc);
            len0 = WASM_VECTOR_LEN;
            ptr1 = passArrayF64ToWasm0(fine_place, wasm.__wbindgen_malloc);
            len1 = WASM_VECTOR_LEN;
            ptr2 = passArrayF32ToWasm0(wide, wasm.__wbindgen_malloc);
            len2 = WASM_VECTOR_LEN;
            ptr3 = passArrayF64ToWasm0(wide_place, wasm.__wbindgen_malloc);
            len3 = WASM_VECTOR_LEN;
        } catch (e) {
            if (ptr3) { wasm.__wbindgen_free(ptr3, len3 * 8, 8); }
            if (ptr2) { wasm.__wbindgen_free(ptr2, len2 * 4, 4); }
            if (ptr1) { wasm.__wbindgen_free(ptr1, len1 * 8, 8); }
            if (ptr0) { wasm.__wbindgen_free(ptr0, len0 * 4, 4); }
            throw e;
        }
        const ret = wasm.relief_new(ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3);
        this.__wbg_ptr = ret;
        ReliefFinalization.register(this, this.__wbg_ptr, this);
        return this;
    }
}
if (Symbol.dispose) Relief.prototype[Symbol.dispose] = Relief.prototype.free;

/**
 * Obstacles and ways on a 1 m grid, and the cheapest line between them.
 */
export class Routes {
    __destroy_into_raw() {
        const ptr = this.__wbg_ptr;
        this.__wbg_ptr = 0;
        RoutesFinalization.unregister(this);
        return ptr;
    }
    free() {
        const ptr = this.__destroy_into_raw();
        wasm.__wbg_routes_free(ptr, 0);
    }
    /**
     * @param {number} id
     * @returns {number}
     */
    blocked(id) {
        const ret = wasm.routes_blocked(this.__wbg_ptr, id);
        return ret;
    }
    /**
     * Mark the cells in or within `grow` metres of an open ring.
     * @param {Float64Array | number[]} ring
     * @param {number} grow
     * @param {number} value
     */
    fill(ring, grow, value) {
        const val2 = +grow;
        const val3 = +value;
        const ptr0 = passArrayF64ToWasm0(ring, wasm.__wbindgen_malloc);
        const len0 = WASM_VECTOR_LEN;
        wasm.routes_fill(this.__wbg_ptr, ptr0, len0, val2, val3);
    }
    /**
     * Cheapest line to the cell `target`, or, when that is negative, to any
     * way whose label is set in `accept`. Empty when there is none.
     * @param {number} x
     * @param {number} z
     * @param {number} target
     * @param {Uint8Array | number[]} accept
     * @param {number} limit
     * @param {number} within
     * @returns {Float64Array}
     */
    find(x, z, target, accept, limit, within) {
        const val2 = +x;
        const val3 = +z;
        const val4 = +target;
        const val5 = +limit;
        const val6 = +within;
        const ptr0 = passArray8ToWasm0(accept, wasm.__wbindgen_malloc);
        const len0 = WASM_VECTOR_LEN;
        const ret = wasm.routes_find(this.__wbg_ptr, val2, val3, val4, ptr0, len0, val5, val6);
        var v7 = getArrayF64FromWasm0(ret[0], ret[1]).slice();
        wasm.__wbindgen_free(ret[0], ret[1] * 8, 8);
        return v7;
    }
    /**
     * Cell of a point, or -1 outside the grid.
     * @param {number} x
     * @param {number} z
     * @returns {number}
     */
    id(x, z) {
        const ret = wasm.routes_id(this.__wbg_ptr, x, z);
        return ret;
    }
    /**
     * @param {number} x0
     * @param {number} z0
     * @param {number} w
     * @param {number} h
     */
    constructor(x0, z0, w, h) {
        const ret = wasm.routes_new(x0, z0, w, h);
        this.__wbg_ptr = ret;
        RoutesFinalization.register(this, this.__wbg_ptr, this);
        return this;
    }
    /**
     * Give the cells under a way to that way.
     * @param {Float64Array | number[]} line
     * @param {number} half
     * @param {number} label
     */
    own(line, half, label) {
        const val2 = +half;
        const val3 = +label;
        const ptr0 = passArrayF64ToWasm0(line, wasm.__wbindgen_malloc);
        const len0 = WASM_VECTOR_LEN;
        wasm.routes_own(this.__wbg_ptr, ptr0, len0, val2, val3);
    }
    /**
     * @param {number} id
     * @returns {number}
     */
    owner(id) {
        const ret = wasm.routes_owner(this.__wbg_ptr, id);
        return ret;
    }
    /**
     * Steps, columns and canopies of a finished model are obstacles too.
     * @param {Uint8Array | number[]} bits
     * @param {number} n
     * @param {number} x0
     * @param {number} z0
     * @param {number} cell
     */
    stamp(bits, n, x0, z0, cell) {
        const val2 = +n;
        const val3 = +x0;
        const val4 = +z0;
        const val5 = +cell;
        const ptr0 = passArray8ToWasm0(bits, wasm.__wbindgen_malloc);
        const len0 = WASM_VECTOR_LEN;
        wasm.routes_stamp(this.__wbg_ptr, ptr0, len0, val2, val3, val4, val5);
    }
}
if (Symbol.dispose) Routes.prototype[Symbol.dispose] = Routes.prototype.free;

/**
 * Walls and walkable steps of one building, read from its finished meshes.
 * Fill it with `add`, then call `build`; the triangles are dropped afterwards.
 */
export class Solids {
    __destroy_into_raw() {
        const ptr = this.__wbg_ptr;
        this.__wbg_ptr = 0;
        SolidsFinalization.unregister(this);
        return ptr;
    }
    free() {
        const ptr = this.__destroy_into_raw();
        wasm.__wbg_solids_free(ptr, 0);
    }
    /**
     * `index` and `instances` may be empty; `instances` holds 16 numbers each.
     * @param {Float32Array | number[]} positions
     * @param {Uint32Array | number[]} index
     * @param {Float64Array | number[]} world
     * @param {Float32Array | number[]} instances
     */
    add(positions, index, world, instances) {
        let ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3;
        try {
            ptr0 = passArrayF32ToWasm0(positions, wasm.__wbindgen_malloc);
            len0 = WASM_VECTOR_LEN;
            ptr1 = passArray32ToWasm0(index, wasm.__wbindgen_malloc);
            len1 = WASM_VECTOR_LEN;
            ptr2 = passArrayF64ToWasm0(world, wasm.__wbindgen_malloc);
            len2 = WASM_VECTOR_LEN;
            ptr3 = passArrayF32ToWasm0(instances, wasm.__wbindgen_malloc);
            len3 = WASM_VECTOR_LEN;
        } catch (e) {
            if (ptr3) { wasm.__wbindgen_free(ptr3, len3 * 4, 4); }
            if (ptr2) { wasm.__wbindgen_free(ptr2, len2 * 8, 8); }
            if (ptr1) { wasm.__wbindgen_free(ptr1, len1 * 4, 4); }
            if (ptr0) { wasm.__wbindgen_free(ptr0, len0 * 4, 4); }
            throw e;
        }
        wasm.solids_add(this.__wbg_ptr, ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3);
    }
    /**
     * @returns {Uint8Array}
     */
    bits() {
        const ret = wasm.solids_bits(this.__wbg_ptr);
        var v1 = getArrayU8FromWasm0(ret[0], ret[1]).slice();
        wasm.__wbindgen_free(ret[0], ret[1] * 1, 1);
        return v1;
    }
    /**
     * Returns the grid size. `doors` lists the x,z of the modelled entrances
     * whose steps should become floor.
     * @param {Float64Array | number[]} ring
     * @param {number} cx
     * @param {number} cz
     * @param {number} radius
     * @param {Float64Array | number[]} doors
     * @returns {number}
     */
    build(ring, cx, cz, radius, doors) {
        const val3 = +cx;
        const val4 = +cz;
        const val5 = +radius;
        let ptr0, len0, ptr1, len1;
        try {
            ptr0 = passArrayF64ToWasm0(ring, wasm.__wbindgen_malloc);
            len0 = WASM_VECTOR_LEN;
            ptr1 = passArrayF64ToWasm0(doors, wasm.__wbindgen_malloc);
            len1 = WASM_VECTOR_LEN;
        } catch (e) {
            if (ptr1) { wasm.__wbindgen_free(ptr1, len1 * 8, 8); }
            if (ptr0) { wasm.__wbindgen_free(ptr0, len0 * 8, 8); }
            throw e;
        }
        const ret = wasm.solids_build(this.__wbg_ptr, ptr0, len0, val3, val4, val5, ptr1, len1);
        return ret >>> 0;
    }
    /**
     * Height of the walkable steps per cell, empty when there are none.
     * @returns {Float32Array}
     */
    floor() {
        const ret = wasm.solids_floor(this.__wbg_ptr);
        var v1 = getArrayF32FromWasm0(ret[0], ret[1]).slice();
        wasm.__wbindgen_free(ret[0], ret[1] * 4, 4);
        return v1;
    }
    /**
     * @param {Relief} relief
     */
    constructor(relief) {
        _assertClass(relief, Relief);
        var ptr0 = relief.__destroy_into_raw();
        const ret = wasm.solids_new(ptr0);
        this.__wbg_ptr = ret;
        SolidsFinalization.register(this, this.__wbg_ptr, this);
        return this;
    }
}
if (Symbol.dispose) Solids.prototype[Symbol.dispose] = Solids.prototype.free;

/**
 * @param {Float64Array | number[]} candidates
 * @param {Float64Array | number[]} campus
 * @param {Float64Array | number[]} buildings
 * @param {Float64Array | number[]} roads
 * @param {number} limit
 * @returns {Float64Array}
 */
export function place_trees(candidates, campus, buildings, roads, limit) {
    const val5 = +limit;
    let ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3;
    try {
        ptr0 = passArrayF64ToWasm0(candidates, wasm.__wbindgen_malloc);
        len0 = WASM_VECTOR_LEN;
        ptr1 = passArrayF64ToWasm0(campus, wasm.__wbindgen_malloc);
        len1 = WASM_VECTOR_LEN;
        ptr2 = passArrayF64ToWasm0(buildings, wasm.__wbindgen_malloc);
        len2 = WASM_VECTOR_LEN;
        ptr3 = passArrayF64ToWasm0(roads, wasm.__wbindgen_malloc);
        len3 = WASM_VECTOR_LEN;
    } catch (e) {
        if (ptr3) { wasm.__wbindgen_free(ptr3, len3 * 8, 8); }
        if (ptr2) { wasm.__wbindgen_free(ptr2, len2 * 8, 8); }
        if (ptr1) { wasm.__wbindgen_free(ptr1, len1 * 8, 8); }
        if (ptr0) { wasm.__wbindgen_free(ptr0, len0 * 8, 8); }
        throw e;
    }
    const ret = wasm.place_trees(ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3, val5);
    var v6 = getArrayF64FromWasm0(ret[0], ret[1]).slice();
    wasm.__wbindgen_free(ret[0], ret[1] * 8, 8);
    return v6;
}

/**
 * Shapes the walkable ground. Every building stands at its own floor and keeps
 * the hillside up to its walls (the downhill side shows the foundation, the
 * uphill side is retained by the wall), fields and ponds are level, every road
 * and stair gets one smooth long profile whose grade is capped, and the ground
 * between them follows the hill with banks no steeper than a cut slope.
 * Returns the heights followed by the level of every land record.
 * Lands: [is water, 0, …]; buildings: [floor, 0, …];
 * roads: [width, 0 carriageway | 1 on foot | 2 steps, …], without bridges and tunnels.
 * @param {Float64Array | number[]} grid
 * @param {Float64Array | number[]} source
 * @param {Float32Array | number[]} relief
 * @param {Float64Array | number[]} lands
 * @param {Float64Array | number[]} parking
 * @param {Float64Array | number[]} buildings
 * @param {Float64Array | number[]} roads
 * @returns {Float32Array}
 */
export function shape_ground(grid, source, relief, lands, parking, buildings, roads) {
    let ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3, ptr4, len4, ptr5, len5, ptr6, len6;
    try {
        ptr0 = passArrayF64ToWasm0(grid, wasm.__wbindgen_malloc);
        len0 = WASM_VECTOR_LEN;
        ptr1 = passArrayF64ToWasm0(source, wasm.__wbindgen_malloc);
        len1 = WASM_VECTOR_LEN;
        ptr2 = passArrayF32ToWasm0(relief, wasm.__wbindgen_malloc);
        len2 = WASM_VECTOR_LEN;
        ptr3 = passArrayF64ToWasm0(lands, wasm.__wbindgen_malloc);
        len3 = WASM_VECTOR_LEN;
        ptr4 = passArrayF64ToWasm0(parking, wasm.__wbindgen_malloc);
        len4 = WASM_VECTOR_LEN;
        ptr5 = passArrayF64ToWasm0(buildings, wasm.__wbindgen_malloc);
        len5 = WASM_VECTOR_LEN;
        ptr6 = passArrayF64ToWasm0(roads, wasm.__wbindgen_malloc);
        len6 = WASM_VECTOR_LEN;
    } catch (e) {
        if (ptr6) { wasm.__wbindgen_free(ptr6, len6 * 8, 8); }
        if (ptr5) { wasm.__wbindgen_free(ptr5, len5 * 8, 8); }
        if (ptr4) { wasm.__wbindgen_free(ptr4, len4 * 8, 8); }
        if (ptr3) { wasm.__wbindgen_free(ptr3, len3 * 8, 8); }
        if (ptr2) { wasm.__wbindgen_free(ptr2, len2 * 4, 4); }
        if (ptr1) { wasm.__wbindgen_free(ptr1, len1 * 8, 8); }
        if (ptr0) { wasm.__wbindgen_free(ptr0, len0 * 8, 8); }
        throw e;
    }
    const ret = wasm.shape_ground(ptr0, len0, ptr1, len1, ptr2, len2, ptr3, len3, ptr4, len4, ptr5, len5, ptr6, len6);
    var v8 = getArrayF32FromWasm0(ret[0], ret[1]).slice();
    wasm.__wbindgen_free(ret[0], ret[1] * 4, 4);
    return v8;
}
function __wbg_get_imports() {
    const import0 = {
        __proto__: null,
        __wbg___wbindgen_throw_4c88d8bf264fd984: function(arg0, arg1) {
            throw new Error(getStringFromWasm0(arg0, arg1));
        },
        __wbindgen_init_externref_table: function() {
            const table = wasm.__wbindgen_externrefs;
            table.set(0, undefined);
            table.set(1024, undefined);
            table.set(1025, null);
            table.set(1026, true);
            table.set(1027, false);
        },
    };
    return {
        __proto__: null,
        "./placement_bg.js": import0,
    };
}

const ApproachesFinalization = (typeof FinalizationRegistry === 'undefined')
    ? { register: () => {}, unregister: () => {} }
    : new FinalizationRegistry(ptr => wasm.__wbg_approaches_free(ptr, 1));
const RegionsFinalization = (typeof FinalizationRegistry === 'undefined')
    ? { register: () => {}, unregister: () => {} }
    : new FinalizationRegistry(ptr => wasm.__wbg_regions_free(ptr, 1));
const ReliefFinalization = (typeof FinalizationRegistry === 'undefined')
    ? { register: () => {}, unregister: () => {} }
    : new FinalizationRegistry(ptr => wasm.__wbg_relief_free(ptr, 1));
const RoutesFinalization = (typeof FinalizationRegistry === 'undefined')
    ? { register: () => {}, unregister: () => {} }
    : new FinalizationRegistry(ptr => wasm.__wbg_routes_free(ptr, 1));
const SolidsFinalization = (typeof FinalizationRegistry === 'undefined')
    ? { register: () => {}, unregister: () => {} }
    : new FinalizationRegistry(ptr => wasm.__wbg_solids_free(ptr, 1));

function _assertClass(instance, klass) {
    if (!(instance instanceof klass)) {
        throw new Error(`expected instance of ${klass.name}`);
    }
}

function getArrayF32FromWasm0(ptr, len) {
    ptr = ptr >>> 0;
    return getFloat32ArrayMemory0().subarray(ptr / 4, ptr / 4 + len);
}

function getArrayF64FromWasm0(ptr, len) {
    ptr = ptr >>> 0;
    return getFloat64ArrayMemory0().subarray(ptr / 8, ptr / 8 + len);
}

function getArrayU8FromWasm0(ptr, len) {
    ptr = ptr >>> 0;
    return getUint8ArrayMemory0().subarray(ptr / 1, ptr / 1 + len);
}

let cachedFloat32ArrayMemory0 = null;
function getFloat32ArrayMemory0() {
    if (cachedFloat32ArrayMemory0 === null || cachedFloat32ArrayMemory0.byteLength === 0) {
        cachedFloat32ArrayMemory0 = new Float32Array(wasm.memory.buffer);
    }
    return cachedFloat32ArrayMemory0;
}

let cachedFloat64ArrayMemory0 = null;
function getFloat64ArrayMemory0() {
    if (cachedFloat64ArrayMemory0 === null || cachedFloat64ArrayMemory0.byteLength === 0) {
        cachedFloat64ArrayMemory0 = new Float64Array(wasm.memory.buffer);
    }
    return cachedFloat64ArrayMemory0;
}

function getStringFromWasm0(ptr, len) {
    ptr = ptr >>> 0;
    return decodeText(getUint8ArrayMemory0().subarray(ptr, ptr + len));
}

let cachedUint32ArrayMemory0 = null;
function getUint32ArrayMemory0() {
    if (cachedUint32ArrayMemory0 === null || cachedUint32ArrayMemory0.byteLength === 0) {
        cachedUint32ArrayMemory0 = new Uint32Array(wasm.memory.buffer);
    }
    return cachedUint32ArrayMemory0;
}

let cachedUint8ArrayMemory0 = null;
function getUint8ArrayMemory0() {
    if (cachedUint8ArrayMemory0 === null || cachedUint8ArrayMemory0.byteLength === 0) {
        cachedUint8ArrayMemory0 = new Uint8Array(wasm.memory.buffer);
    }
    return cachedUint8ArrayMemory0;
}

function passArray32ToWasm0(arg, malloc) {
    const ptr = malloc(arg.length * 4, 4) >>> 0;
    getUint32ArrayMemory0().set(arg, ptr / 4);
    WASM_VECTOR_LEN = arg.length;
    return ptr;
}

function passArray8ToWasm0(arg, malloc) {
    const ptr = malloc(arg.length * 1, 1) >>> 0;
    getUint8ArrayMemory0().set(arg, ptr / 1);
    WASM_VECTOR_LEN = arg.length;
    return ptr;
}

function passArrayF32ToWasm0(arg, malloc) {
    const ptr = malloc(arg.length * 4, 4) >>> 0;
    getFloat32ArrayMemory0().set(arg, ptr / 4);
    WASM_VECTOR_LEN = arg.length;
    return ptr;
}

function passArrayF64ToWasm0(arg, malloc) {
    const ptr = malloc(arg.length * 8, 8) >>> 0;
    getFloat64ArrayMemory0().set(arg, ptr / 8);
    WASM_VECTOR_LEN = arg.length;
    return ptr;
}

let cachedTextDecoder = new TextDecoder('utf-8', { ignoreBOM: true });
cachedTextDecoder.decode();
const MAX_SAFARI_DECODE_BYTES = 2146435072;
let numBytesDecoded = 0;
function decodeText(bytes) {
    numBytesDecoded += bytes.length;
    if (numBytesDecoded >= MAX_SAFARI_DECODE_BYTES) {
        cachedTextDecoder = new TextDecoder('utf-8', { ignoreBOM: true });
        cachedTextDecoder.decode();
        numBytesDecoded = bytes.length;
    }
    return cachedTextDecoder.decode(bytes);
}

let WASM_VECTOR_LEN = 0;

let wasmModule, wasmInstance, wasm;
function __wbg_finalize_init(instance, module) {
    wasmInstance = instance;
    wasm = instance.exports;
    wasmModule = module;
    cachedFloat32ArrayMemory0 = null;
    cachedFloat64ArrayMemory0 = null;
    cachedUint32ArrayMemory0 = null;
    cachedUint8ArrayMemory0 = null;
    wasm.__wbindgen_start();
    return wasm;
}

async function __wbg_load(module, imports) {
    if (typeof Response === 'function' && module instanceof Response) {
        if (!module.ok) {
            throw new Error(`failed to fetch Wasm: ${module.status} ${module.statusText} fetching '${module.url}'`);
        }

        if (typeof WebAssembly.instantiateStreaming === 'function') {
            try {
                return await WebAssembly.instantiateStreaming(module, imports);
            } catch (e) {
                const validResponse = expectedResponseType(module.type);

                if (validResponse && module.headers.get('Content-Type') !== 'application/wasm') {
                    console.warn("`WebAssembly.instantiateStreaming` failed because your server does not serve Wasm with `application/wasm` MIME type. Falling back to `WebAssembly.instantiate` which is slower. Original error:\n", e);

                } else { throw e; }
            }
        }

        const bytes = await module.arrayBuffer();
        return await WebAssembly.instantiate(bytes, imports);
    } else {
        const instance = await WebAssembly.instantiate(module, imports);

        if (instance instanceof WebAssembly.Instance) {
            return { instance, module };
        } else {
            return instance;
        }
    }

    function expectedResponseType(type) {
        switch (type) {
            case 'basic': case 'cors': case 'default': return true;
        }
        return false;
    }
}

function initSync(module) {
    if (wasm !== undefined) return wasm;


    if (module !== undefined) {
        if (Object.getPrototypeOf(module) === Object.prototype) {
            ({module} = module)
        } else {
            console.warn('using deprecated parameters for `initSync()`; pass a single object instead')
        }
    }

    const imports = __wbg_get_imports();
    if (!(module instanceof WebAssembly.Module)) {
        module = new WebAssembly.Module(module);
    }
    const instance = new WebAssembly.Instance(module, imports);
    return __wbg_finalize_init(instance, module);
}

let __wbg_init_promise;
async function __wbg_init(module_or_path) {
    if (wasm !== undefined) return wasm;
    if (__wbg_init_promise === undefined) {
        __wbg_init_promise = __wbg_init_once(module_or_path);
        __wbg_init_promise.catch(() => { __wbg_init_promise = undefined; });
    }
    return __wbg_init_promise;
}

async function __wbg_init_once(module_or_path) {

    if (module_or_path !== undefined) {
        if (Object.getPrototypeOf(module_or_path) === Object.prototype) {
            ({module_or_path} = module_or_path)
        } else {
            console.warn('using deprecated parameters for the initialization function; pass a single object instead')
        }
    }

    if (module_or_path === undefined) {
        module_or_path = new URL('placement_bg.wasm', import.meta.url);
    }
    const imports = __wbg_get_imports();

    if (typeof module_or_path === 'string' || (typeof Request === 'function' && module_or_path instanceof Request) || (typeof URL === 'function' && module_or_path instanceof URL)) {
        module_or_path = fetch(module_or_path);
    }

    const { instance, module } = await __wbg_load(await module_or_path, imports);

    return __wbg_finalize_init(instance, module);
}

export { initSync, __wbg_init as default };
