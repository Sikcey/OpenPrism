using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;

namespace OpenPrism.Core;

public sealed partial class AppBackend
{
    private static string? StartupNetworkBlocker(ConnectionMethod method)
    {
        foreach (string service in new[] { "nsi", "Tcpip" }) {
            if (ReadService(service) != 4) return $"Windows service {service} is not running.";
        }

        uint? zapretInterface = method == ConnectionMethod.Zapret ? ZapretEgress.Detect().Index : null;
        bool waitingForDhcp = false;
        foreach (var adapter in NetworkInterface.GetAllNetworkInterfaces()) {
            if (adapter.OperationalStatus != OperationalStatus.Up || adapter.NetworkInterfaceType == NetworkInterfaceType.Loopback) continue;
            var properties = adapter.GetIPProperties();
            var ipv4 = properties.GetIPv4Properties();
            if (zapretInterface.HasValue && ipv4?.Index != zapretInterface.Value) continue;

            foreach (var unicast in properties.UnicastAddresses) {
                var address = unicast.Address;
                if (unicast.DuplicateAddressDetectionState != DuplicateAddressDetectionState.Preferred || IPAddress.IsLoopback(address)) continue;
                bool isIpv4 = address.AddressFamily == AddressFamily.InterNetwork;
                if (isIpv4 ? address.ToString().StartsWith("169.254.", StringComparison.Ordinal) : zapretInterface.HasValue || address.IsIPv6LinkLocal) continue;
                if (!properties.GatewayAddresses.Any(gateway => gateway.Address.AddressFamily == address.AddressFamily &&
                    !gateway.Address.Equals(IPAddress.Any) && !gateway.Address.Equals(IPAddress.IPv6Any))) continue;
                if (isIpv4 && ipv4?.IsDhcpEnabled == true && ReadService("Dhcp") != 4) {
                    waitingForDhcp = true;
                    continue;
                }
                return null;
            }
        }

        return waitingForDhcp ? "Windows DHCP Client is not running." : "No active adapter has a usable IP address and gateway.";
    }
}
