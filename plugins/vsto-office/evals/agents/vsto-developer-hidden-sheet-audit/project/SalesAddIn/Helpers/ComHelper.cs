using System.Runtime.InteropServices;

namespace SalesAddIn.Helpers
{
    internal static class ComHelper
    {
        /// <summary>Releases a COM object this code obtained itself, and clears the variable.</summary>
        public static void SafeRelease<T>(ref T comObject) where T : class
        {
            if (comObject != null && Marshal.IsComObject(comObject))
            {
                Marshal.ReleaseComObject(comObject);
            }
            comObject = null;
        }
    }
}
