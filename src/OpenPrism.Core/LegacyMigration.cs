using Microsoft.Win32;

namespace OpenPrism.Core;

public sealed partial class AppBackend
{
    private const string LegacyBrokerName = "WGTunBroker";
    private const string LegacyMigrationMarker = "wgtun-migrated";
    private static readonly string LegacyBrokerRoot = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "WGTun", "Broker");

    public static async Task<OperationResult> MigrateUserProfileAsync()
    {
        await Gate.WaitAsync();
        try {
            string legacy = Path.Combine(Path.GetDirectoryName(Root)!, "WGTun");
            string marker = FileAt(LegacyMigrationMarker);
            if (!Directory.Exists(legacy) || File.Exists(marker)) return new(true, "Profile is up to date.");
            foreach (string name in new[] { "settings.json", "wireguard.dpapi", "wgcf-account.dpapi", "warp-profile.dpapi", "warp-consent.json" }) {
                string source = Path.Combine(legacy, name);
                if (!File.Exists(source) || File.Exists(FileAt(name))) continue;
                VerifyPlainFile(source);
                await AtomicWriteAsync(FileAt(name), await File.ReadAllBytesAsync(source), overwrite: false);
            }
            await AtomicWriteAsync(marker, [], overwrite: false);
            return new(true, "Previous profile migrated.");
        } finally { Gate.Release(); }
    }

    private static void VerifyPlainFile(string path)
    {
        for (var dir = new FileInfo(path).Directory; dir != null; dir = dir.Parent)
            if ((dir.Attributes & FileAttributes.ReparsePoint) != 0) throw new IOException("Migration paths cannot use links.");
        var info = new FileInfo(path);
        if ((info.Attributes & FileAttributes.ReparsePoint) != 0 || info.Length > 1048576)
            throw new IOException("Invalid migration file: " + info.Name);
    }

    private static bool VerifyLegacyBroker(out bool wasRunning)
    {
        wasRunning = false;
        using var key = Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\" + LegacyBrokerName);
        if (key == null) return false;
        string exe = Path.Combine(LegacyBrokerRoot, "WGTun.Service.exe");
        string owner = Path.Combine(LegacyBrokerRoot, "owner.txt");
        if (!string.Equals(key.GetValue("ImagePath") as string, "\"" + exe + "\" --broker-service " + IdentitySid, StringComparison.OrdinalIgnoreCase))
            throw new IOException("The previous service does not belong to this Windows account.");
        VerifyPlainFile(owner);
        if (File.ReadAllText(owner) != IdentitySid) throw new UnauthorizedAccessException("The previous service has a different owner.");
        uint? state = ReadService(LegacyBrokerName);
        wasRunning = state is not (null or 1);
        return state != null && (wasRunning || !Equals(key.GetValue("Start"), 4) || ReadService(BrokerName) == null);
    }

    private static void ImportLegacyServiceProfile()
    {
        string source = Path.Combine(LegacyBrokerRoot, "data", "last-profile.dpapi");
        if (File.Exists(SavedTunnelFile) || !File.Exists(source)) return;
        VerifyPlainFile(source);
        var saved = System.Text.Json.JsonSerializer.Deserialize<SavedTunnel>(Protect(File.ReadAllBytes(source), true, true));
        if (saved == null) throw new IOException("The previous service profile could not be read.");
        SaveBrokerTunnel(saved);
    }

    private static void ImportLegacyComponent(string component)
    {
        string oldDependencies = Path.Combine(LegacyBrokerRoot, "dependencies");
        if (!Directory.Exists(Path.Combine(oldDependencies, component))) return;
        string stage = Path.Combine(BrokerRoot, "migration-" + Guid.NewGuid().ToString("N"));
        CreatePrivateDirectory(stage, true);
        using var snapshot = new ProtectedDependencySnapshot(stage);
        foreach (string relative in SingBoxDependencies.PinnedRelativePaths.Where(path => path.StartsWith(component + "/", StringComparison.Ordinal))) {
            string source = Path.Combine(oldDependencies, relative);
            VerifyNoReparse(Path.GetDirectoryName(source)!);
            if (!File.Exists(source)) return;
            if ((File.GetAttributes(source) & FileAttributes.ReparsePoint) != 0)
                throw new IOException("Migration files cannot use links.");
            string target = Path.Combine(stage, relative);
            Directory.CreateDirectory(Path.GetDirectoryName(target)!);
            File.Copy(source, target);
            if (!SingBoxDependencies.IsPinnedFile(stage, relative)) return;
        }
        SingBoxDependencies.ValidateComponent(stage, component);
        CopyStagedDependencies(stage, component);
    }
}
