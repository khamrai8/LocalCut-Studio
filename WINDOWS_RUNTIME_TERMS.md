# Windows runtime prerequisites and third-party terms

## For users

LocalCut Studio's application source is MIT-licensed. That license does not
grant rights to any Microsoft code or other third-party component.

Install the current Microsoft Visual C++ v14 Redistributable **x64** directly
from Microsoft's official download page, if not already installed:

https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

Select the x64 package. The prior Windows build used runtime version 14.51.36247.0; the proposed
launcher checks for at least that version. Validate the new build on Windows. Review the installer and its license terms. Extract the entire
LocalCut Studio ZIP, then run START_LOCALCUT.bat (which checks the registered
runtime and offers to open Microsoft's page) or run LocalCut-Studio.exe directly
after the prerequisite is installed. On first normal EXE launch, read and explicitly
accept WINDOWS_BINARY_TERMS.txt and the bundled Python license; declining exits.
Acceptance is stored locally as a hash of those documents, not as an identity or
remote record. A changed document requires acceptance again. This draft is not
legal clearance or a substitute for the applicable Microsoft agreement. No Microsoft installer or app-local
CRT DLL is shipped by LocalCut Studio.

## For redistributors

The upstream Windows CPython binary license, included at
ThirdPartyNotices/Python/LICENSE.txt, contains additional conditions for linked
Microsoft Distributable Code. Follow those conditions and the applicable
Microsoft terms; excluding separately shipped CRT DLLs does not remove the
obligations for any Microsoft code already linked into the remaining files.

In particular, preserve Microsoft notices, avoid misleading use of Microsoft's
marks or endorsement, restrict Microsoft code to its permitted platforms and
uses, and require onward distributors and external end users to agree to
protections at least equivalent to Microsoft's applicable terms. Review the
exact upstream license and applicable Microsoft agreement before distribution.
This summary does not replace either agreement or impose these terms on the
MIT-licensed LocalCut Studio source itself.

Official references:

- https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files/
- https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist
- https://docs.python.org/3.14/license.html

This is a distribution review candidate. Neither this notice nor the automated
removal of app-local runtime DLLs constitutes legal clearance.
