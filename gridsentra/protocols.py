"""Optional read-only gateway adapters. Explicit point mapping required."""
import time, uuid, json, asyncio

def event(point,value,quality='Good',observed=None):
    return dict(event_id=str(uuid.uuid4()),point=point,value=value,quality=quality,observed=time.time() if observed is None else observed)

def modbus_read(host,port,mappings):
    from pymodbus.client import ModbusTcpClient
    client=ModbusTcpClient(host,port=port,timeout=3)
    try:
        if not client.connect():raise ConnectionError('Modbus unavailable')
        for m in mappings:
            r=client.read_input_registers(int(m['address']),count=1,device_id=int(m.get('device_id',1)))
            if not r.isError():yield event(m['point'],r.registers[0]*float(m.get('scale',1))+float(m.get('offset',0)))
    finally:client.close()

async def opcua_read(url,mappings):
    from asyncua import Client
    async with Client(url,timeout=5) as client:
        for m in mappings:
            d=await client.get_node(m['node']).read_data_value()
            if d.StatusCode.is_good() and d.SourceTimestamp is not None:
                yield event(m['point'],d.Value.Value,observed=d.SourceTimestamp.timestamp())

def mqtt_event(payload,point):
    d=json.loads(payload)
    return event(point,d['value'],d['quality'],float(d['observed']))
