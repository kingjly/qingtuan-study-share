"""Read connected Windows network identities without requesting Wi-Fi location access.

MSFT_NetConnectionProfile.InstanceID can identify the adapter, not the network.
Join it to INetworkConnection.GetAdapterId and INetwork.GetNetworkId. These GUID
results aren't automation-compatible, so use the typed netlistmgr.h interfaces.
The calling thread owns the COM apartment.
"""
from contextlib import contextmanager
from ctypes import (HRESULT, POINTER, WINFUNCTYPE, byref, c_long, c_short, c_ubyte,
                    c_ulong, c_void_p, windll)
from uuid import UUID

_GUID = c_ubyte * 16
_MANAGER = _GUID.from_buffer_copy(UUID('DCB00C01-570F-4A9B-8D69-199FDBA5723B').bytes_le)
_INTERFACE = _GUID.from_buffer_copy(UUID('DCB00000-570F-4A9B-8D69-199FDBA5723B').bytes_le)

# Slots include IUnknown, IDispatch and, on the enumerator, get__NewEnum.
_release = WINFUNCTYPE(c_ulong)(2, 'Release')
_connections = WINFUNCTYPE(HRESULT, POINTER(c_void_p))(9, 'GetNetworkConnections')
_next = WINFUNCTYPE(HRESULT, c_ulong, POINTER(c_void_p), POINTER(c_ulong))(8, 'Next')
_connected = WINFUNCTYPE(HRESULT, POINTER(c_short))(9, 'get_IsConnected')
_adapter = WINFUNCTYPE(HRESULT, POINTER(_GUID))(12, 'GetAdapterId')
_network = WINFUNCTYPE(HRESULT, POINTER(c_void_p))(7, 'GetNetwork')
_network_id = WINFUNCTYPE(HRESULT, POINTER(_GUID))(11, 'GetNetworkId')
_category = WINFUNCTYPE(HRESULT, POINTER(c_long))(18, 'GetCategory')


@contextmanager
def _owned(ptr):
    if not ptr:
        raise OSError('Windows 网络信息不可用。')
    try:
        yield
    finally:
        _release(ptr)


def connected_profiles():
    """Return (adapter GUID, network GUID, category) for active connections only."""
    manager, connections = c_void_p(), c_void_p()
    # CLSCTX_ALL. CoInitialize/CoUninitialize are paired by query_windows.
    result = windll.ole32.CoCreateInstance(byref(_MANAGER), None, 23,
                                           byref(_INTERFACE), byref(manager))
    if result < 0:
        raise OSError('Windows 网络列表不可用。')
    rows = []
    with _owned(manager):
        _connections(manager, byref(connections))
        with _owned(connections):
            while True:
                conn, count = c_void_p(), c_ulong()
                _next(connections, 1, byref(conn), byref(count))
                if not count.value:
                    break
                with _owned(conn):
                    active = c_short()
                    _connected(conn, byref(active))
                    if not active.value:
                        continue
                    nic, profile = _GUID(), _GUID()
                    network, category = c_void_p(), c_long()
                    _adapter(conn, byref(nic))
                    _network(conn, byref(network))
                    with _owned(network):
                        _network_id(network, byref(profile))
                        _category(network, byref(category))
                    if any(nic) and any(profile):
                        rows.append((str(UUID(bytes_le=bytes(nic))),
                                     str(UUID(bytes_le=bytes(profile))), category.value))
    return rows
