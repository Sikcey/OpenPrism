using System.Text.Json;
using System.Text.RegularExpressions;

namespace OpenPrism.Core;

public sealed record UpdateCheckResult(bool Success, string Message, string CurrentVersion, string? LatestVersion, bool UpdateAvailable, string? ReleaseUrl);

public static class UpdateChecker
{
    public const string CurrentVersion = "0.3.0-preview.3";
    private const string ReleasePage = "https://github.com/Sikcey/OpenPrism/releases/tag/";
    private static readonly Regex ReleaseTag = new(
        @"\Av?(?<core>\d+\.\d+\.\d+)(?:-preview\.(?<preview>\d+))?\z",
        RegexOptions.CultureInvariant | RegexOptions.IgnoreCase);
    private static readonly (Version Core, int Preview) InstalledVersion = ParseVersion(CurrentVersion)!.Value;

    // Stable releases sort after previews of the same version.
    private static (Version Core, int Preview)? ParseVersion(string tag)
    {
        var match = ReleaseTag.Match(tag);
        if (!match.Success || !Version.TryParse(match.Groups["core"].Value, out var core))
            return null;

        var preview = match.Groups["preview"];
        if (!preview.Success)
            return (core, int.MaxValue);

        return int.TryParse(preview.Value, out int number) && number < int.MaxValue
            ? (core, number)
            : null;
    }

    public static async Task<UpdateCheckResult> CheckAsync()
    {
        using var client = new HttpClient { Timeout = TimeSpan.FromSeconds(8) };
        client.DefaultRequestHeaders.UserAgent.ParseAdd("OpenPrism/" + CurrentVersion);
        client.DefaultRequestHeaders.Accept.ParseAdd("application/vnd.github+json");
        try
        {
            using var response = await client.GetAsync("https://api.github.com/repos/Sikcey/OpenPrism/releases?per_page=100");
            response.EnsureSuccessStatusCode();
            using var document = JsonDocument.Parse(await response.Content.ReadAsStringAsync());

            (Version Core, int Preview)? latest = null;
            string? latestTag = null;
            foreach (var release in document.RootElement.EnumerateArray())
            {
                if (release.GetProperty("draft").GetBoolean() ||
                    (InstalledVersion.Preview == int.MaxValue && release.GetProperty("prerelease").GetBoolean()))
                    continue;

                var tag = release.GetProperty("tag_name").GetString();
                if (tag is not null && ParseVersion(tag) is { } version &&
                    (latest is null || version.CompareTo(latest.Value) > 0))
                {
                    latest = version;
                    latestTag = tag;
                }
            }
            if (latestTag is null)
                return new(false, "Yayımlanmış sürüm bulunamadı.", CurrentVersion, null, false, null);

            bool available = latest!.Value.CompareTo(InstalledVersion) > 0;
            return new(true, available ? "Yeni sürüm mevcut." : "Güncel sürümü kullanıyorsunuz.",
                CurrentVersion, latestTag, available, ReleasePage + Uri.EscapeDataString(latestTag));
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException or JsonException or KeyNotFoundException or InvalidOperationException)
        {
            return new(false, "Güncellemeler kontrol edilemedi.", CurrentVersion, null, false, null);
        }
    }
}
