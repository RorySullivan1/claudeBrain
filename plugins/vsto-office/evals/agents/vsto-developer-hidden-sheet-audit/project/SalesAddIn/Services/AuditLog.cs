using System;
using System.IO;

namespace SalesAddIn.Services
{
    /// <summary>Appends one tab-separated line per event to the user's audit file.</summary>
    internal sealed class AuditLog
    {
        private readonly string _path = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "SalesAddIn", "audit.log");

        public void Write(string action, string detail)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(_path));
            File.AppendAllText(_path, $"{DateTime.UtcNow:o}\t{action}\t{detail}{Environment.NewLine}");
        }
    }
}
