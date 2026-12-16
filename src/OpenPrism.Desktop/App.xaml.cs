using System.Threading;
using System.Windows;
namespace OpenPrism.Desktop;
public partial class App : System.Windows.Application
{
    private Mutex? mutex;
    protected override void OnStartup(StartupEventArgs e)
    {
        mutex = new Mutex(true, "Local\\OpenPrism.Desktop", out bool created);
        if (!created) { System.Windows.MessageBox.Show("OpenPrism zaten açık. Sistem tepsisini kontrol et.", "OpenPrism"); Shutdown(); return; }
        base.OnStartup(e);
    }
    protected override void OnExit(ExitEventArgs e) { mutex?.Dispose(); base.OnExit(e); }
}
