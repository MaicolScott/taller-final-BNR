// Ejecución opcional: node frontend/tests/render.test.js desde raiz.
// Simula DOM y API para probar render y polling sin instalar dependencias.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");

class Element {
    constructor() { this.children=[]; this.style={}; this.textContent=""; this.lastChild={textContent:""}; this.hidden=false; this.className=""; }
    replaceChildren(...items) { this.children=items; }
    appendChild(item) { this.children.push(item); return item; }
    insertRow() { return this.appendChild(new Element()); }
    insertCell() { return this.appendChild(new Element()); }
    setAttribute(key,value) { this[key]=value; }
    addEventListener(name,callback) { this[name]=callback; }
    get options() { return this.children; }
}
const dom = new Map();
const byId = id => { if (!dom.has(id)) dom.set(id,new Element()); return dom.get(id); };
class Option extends Element { constructor(text,value){ super(); this.textContent=text; this.value=value; } }
let reading={deviceId:"esp32_demo",temperatura:25.5,humedad:63.2,nivelAgua:3,fecha:new Date().toISOString()};
let alertas=[];
const getData = () => ({actual:reading,historico:[reading],promediosPorHora:[],alertas,tendenciaTemperatura:null,fuente:"redis"});
const ctx = vm.createContext({
    document:{getElementById:byId,createElement:()=>new Element(),createElementNS:()=>new Element()},
    Option, AbortSignal, console, setInterval:()=>{},
    fetch:async route=>({ok:true,json:async()=>route.startsWith("/api/devices")?{devices:["esp32_demo"]}:getData()})
});
vm.runInContext(fs.readFileSync(path.join(__dirname,"../app.js"),"utf8"),ctx);
async function main(){
    // La primera carga async fue programada por app.js.
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(byId("temperature").textContent,"25,50");
    assert.equal(byId("water").textContent,75);
    assert.equal(byId("tankFill").style.height,"75%");
    assert.equal(byId("humidityBar").style.width,"63.2%");
    assert.equal(byId("history").children.length,1);
    assert.equal(byId("alerts").children[0].className,"alert ok");
    assert.match(byId("meta").textContent,/Redis/);
    reading={...reading,temperatura:38.4,nivelAgua:1};
    alertas=[{mensaje:"Temperatura alta"},{mensaje:"Agua baja"}];
    await vm.runInContext("poll()",ctx);
    assert.equal(byId("temperature").textContent,"38,40");
    assert.equal(byId("tankFill").style.height,"25%");
    assert.equal(byId("alerts").children.length,2);
    reading={...reading,fecha:new Date(Date.now()-31000).toISOString()};
    await vm.runInContext("poll()",ctx);
    assert.equal(byId("connection").lastChild.textContent,"Sensor sin señal");
    assert.equal(byId("notice").hidden,false);
    console.log("OK: render inicial, polling, alertas, estanque, historial y señal perdida (DOM simulado).");
}
main().catch(error=>{console.error(error);process.exitCode=1;});
