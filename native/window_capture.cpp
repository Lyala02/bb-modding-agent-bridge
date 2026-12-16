// One fresh image of a verified game window. No monitor capture, input, hooks
// or code injection. Build with the Windows SDK and C++/WinRT headers.
#define NOMINMAX
#include <windows.h>
#include <dwmapi.h>
#include <d3d11.h>
#include <dxgi.h>
#include <wincodec.h>
#include <windows.graphics.capture.interop.h>
#include <windows.graphics.directx.direct3d11.interop.h>
#include <winrt/base.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Graphics.Capture.h>
#include <winrt/Windows.Graphics.DirectX.h>
#include <winrt/Windows.Graphics.DirectX.Direct3D11.h>
#include <filesystem>
#include <iostream>
#include <mutex>
#include <set>
#include <string>
#include <vector>

using namespace winrt;
using namespace winrt::Windows::Graphics::Capture;
using namespace winrt::Windows::Graphics::DirectX;
using namespace winrt::Windows::Graphics::DirectX::Direct3D11;

struct handle_owner {
    HANDLE value;
    explicit handle_owner(HANDLE v) : value(v) {}
    ~handle_owner() { if (value && value != INVALID_HANDLE_VALUE) CloseHandle(value); }
};

static uint64_t creation(HANDLE process) {
    FILETIME a{},b{},c{},d{};
    if (!GetProcessTimes(process,&a,&b,&c,&d)) throw std::runtime_error("Cannot verify process creation");
    return (uint64_t(a.dwHighDateTime)<<32)|a.dwLowDateTime;
}

static void verify(HWND window, DWORD pid, HANDLE process, uint64_t ticks) {
    DWORD actual=0;GetWindowThreadProcessId(window,&actual);
    DWORD code=0;
    if (!IsWindow(window) || actual!=pid || GetAncestor(window,GA_ROOT)!=window || !IsWindowVisible(window)
        || IsIconic(window) || !GetExitCodeProcess(process,&code) || code!=STILL_ACTIVE || creation(process)!=ticks)
        throw std::runtime_error("Owned game window changed, closed, hidden or minimized");
    DWORD cloaked=0;
    check_hresult(DwmGetWindowAttribute(window,DWMWA_CLOAKED,&cloaked,sizeof(cloaked)));
    if (cloaked) throw std::runtime_error("Game window is cloaked");
}

static void png(ID3D11Device* device, ID3D11DeviceContext* context,
                Direct3D11CaptureFrame const& frame, RECT crop, wchar_t const* path) {
    auto access=frame.Surface().as<::Windows::Graphics::DirectX::Direct3D11::IDirect3DDxgiInterfaceAccess>();
    com_ptr<ID3D11Texture2D> texture;
    check_hresult(access->GetInterface(__uuidof(ID3D11Texture2D),texture.put_void()));
    D3D11_TEXTURE2D_DESC desc{};texture->GetDesc(&desc);
    if (desc.Format!=DXGI_FORMAT_B8G8R8A8_UNORM || crop.left<0 || crop.top<0
        || crop.right>LONG(desc.Width) || crop.bottom>LONG(desc.Height))
        throw std::runtime_error("Capture surface geometry/format mismatch");
    desc.Usage=D3D11_USAGE_STAGING;desc.BindFlags=0;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;desc.MiscFlags=0;
    com_ptr<ID3D11Texture2D> staging;check_hresult(device->CreateTexture2D(&desc,nullptr,staging.put()));
    context->CopyResource(staging.get(),texture.get());
    D3D11_MAPPED_SUBRESOURCE mapped{};check_hresult(context->Map(staging.get(),0,D3D11_MAP_READ,0,&mapped));
    struct unmap_owner { ID3D11DeviceContext* c;ID3D11Texture2D* t;~unmap_owner(){c->Unmap(t,0);} } unmap{context,staging.get()};
    UINT width=crop.right-crop.left,height=crop.bottom-crop.top;
    auto pixels=static_cast<BYTE*>(mapped.pData)+size_t(crop.top)*mapped.RowPitch+size_t(crop.left)*4;
    std::set<uint32_t> colors;int low=255,high=0;
    for (UINT y=0;y<height;y+=std::max(1u,height/128)) for (UINT x=0;x<width;x+=std::max(1u,width/128)) {
        auto p=pixels+size_t(y)*mapped.RowPitch+x*4;
        colors.insert((uint32_t(p[0]>>3)<<10)|(uint32_t(p[1]>>3)<<5)|(p[2]>>3));
        for (int k=0;k<3;k++){low=std::min(low,int(p[k]));high=std::max(high,int(p[k]));}
    }
    if (colors.size()<16 || high-low<24) throw std::runtime_error("Blank or nearly uniform frame refused; wait for the game to render");
    com_ptr<IWICImagingFactory> factory;
    check_hresult(CoCreateInstance(CLSID_WICImagingFactory,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(factory.put())));
    com_ptr<IStream> stream;check_hresult(CreateStreamOnHGlobal(nullptr,TRUE,stream.put()));
    com_ptr<IWICBitmapEncoder> encoder;check_hresult(factory->CreateEncoder(GUID_ContainerFormatPng,nullptr,encoder.put()));
    check_hresult(encoder->Initialize(stream.get(),WICBitmapEncoderNoCache));
    com_ptr<IWICBitmapFrameEncode> output;com_ptr<IPropertyBag2> props;
    check_hresult(encoder->CreateNewFrame(output.put(),props.put()));check_hresult(output->Initialize(props.get()));
    check_hresult(output->SetSize(width,height));WICPixelFormatGUID format=GUID_WICPixelFormat32bppBGRA;
    check_hresult(output->SetPixelFormat(&format));
    com_ptr<IWICBitmap> bitmap;
    check_hresult(factory->CreateBitmapFromMemory(width,height,GUID_WICPixelFormat32bppBGRA,mapped.RowPitch,
        mapped.RowPitch*(height-1)+width*4,pixels,bitmap.put()));
    com_ptr<IWICFormatConverter> converter;check_hresult(factory->CreateFormatConverter(converter.put()));
    check_hresult(converter->Initialize(bitmap.get(),format,WICBitmapDitherTypeNone,nullptr,0,WICBitmapPaletteTypeCustom));
    check_hresult(output->WriteSource(converter.get(),nullptr));check_hresult(output->Commit());check_hresult(encoder->Commit());
    STATSTG stat{};check_hresult(stream->Stat(&stat,STATFLAG_NONAME));
    if (stat.cbSize.QuadPart<64 || stat.cbSize.QuadPart>128*1024*1024) throw std::runtime_error("PNG exceeds capture bounds");
    LARGE_INTEGER zero{};check_hresult(stream->Seek(zero,STREAM_SEEK_SET,nullptr));
    std::vector<BYTE> data(size_t(stat.cbSize.QuadPart));ULONG got=0;
    check_hresult(stream->Read(data.data(),ULONG(data.size()),&got));
    if (got!=data.size()) throw std::runtime_error("Incomplete encoded frame");
    handle_owner file(CreateFileW(path,GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr));
    if (file.value==INVALID_HANDLE_VALUE) throw std::runtime_error("Capture output exists or cannot be created");
    DWORD written=0;
    if (!WriteFile(file.value,data.data(),DWORD(data.size()),&written,nullptr) || written!=data.size())
        throw std::runtime_error("Incomplete capture write");
}

int wmain(int argc, wchar_t** argv) {
    try {
        if (argc!=7) throw std::runtime_error("Expected HWND PID creation-ticks executable PNG timeout-ms");
        SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        init_apartment(apartment_type::multi_threaded);
        HWND window=reinterpret_cast<HWND>(std::stoull(argv[1]));DWORD pid=std::stoul(argv[2]);
        uint64_t ticks=std::stoull(argv[3]);DWORD timeout=std::stoul(argv[6]);
        if (timeout<100 || timeout>15000 || std::filesystem::path(argv[4]).filename()!=L"BattleBrothers.exe")
            throw std::runtime_error("Invalid game capture request");
        handle_owner process(OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,pid));
        if (!process.value) throw std::runtime_error("Cannot inspect owned process");
        wchar_t exe[32768]{};DWORD length=32768;
        if (!QueryFullProcessImageNameW(process.value,0,exe,&length)
            || _wcsicmp(std::filesystem::weakly_canonical(exe).c_str(),std::filesystem::weakly_canonical(argv[4]).c_str()))
            throw std::runtime_error("Process image does not match owned game");
        verify(window,pid,process.value,ticks);
        RECT before{},client{};check_hresult(DwmGetWindowAttribute(window,DWMWA_EXTENDED_FRAME_BOUNDS,&before,sizeof(before)));
        if (!GetClientRect(window,&client)) throw std::runtime_error("Cannot inspect game client");
        POINT origin{0,0};if (!ClientToScreen(window,&origin)) throw std::runtime_error("Cannot locate game client");
        LONG width=client.right,height=client.bottom;
        if (width<320 || height<200 || width>8192 || height>8192 || uint64_t(width)*height>20000000)
            throw std::runtime_error("Game client dimensions are outside capture bounds");
        auto factory=get_activation_factory<GraphicsCaptureItem,IGraphicsCaptureItemInterop>();
        GraphicsCaptureItem item{nullptr};check_hresult(factory->CreateForWindow(window,guid_of<GraphicsCaptureItem>(),put_abi(item)));
        if (!GraphicsCaptureSession::IsSupported()) throw std::runtime_error("Windows game-window capture is unsupported");
        com_ptr<ID3D11Device> device;com_ptr<ID3D11DeviceContext> context;
        check_hresult(D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,D3D11_CREATE_DEVICE_BGRA_SUPPORT,
            nullptr,0,D3D11_SDK_VERSION,device.put(),nullptr,context.put()));
        auto dxgi=device.as<IDXGIDevice>();com_ptr<IInspectable> inspectable;
        check_hresult(CreateDirect3D11DeviceFromDXGIDevice(dxgi.get(),inspectable.put()));
        auto direct=inspectable.as<IDirect3DDevice>();
        auto pool=Direct3D11CaptureFramePool::CreateFreeThreaded(direct,DirectXPixelFormat::B8G8R8A8UIntNormalized,2,item.Size());
        auto session=pool.CreateCaptureSession(item);session.IsCursorCaptureEnabled(false);
        handle_owner arrived(CreateEventW(nullptr,TRUE,FALSE,nullptr));
        std::mutex mutex;Direct3D11CaptureFrame latest{nullptr};unsigned count=0;bool accepting=true;
        auto subscription=pool.FrameArrived(auto_revoke,[&](auto const& sender,auto const&) {
            auto frame=sender.TryGetNextFrame();if (!frame)return;
            std::lock_guard<std::mutex> lock(mutex);
            if (accepting) {latest=frame;++count;SetEvent(arrived.value);}
        });
        session.StartCapture();DWORD waited=WaitForSingleObject(arrived.value,timeout);
        Direct3D11CaptureFrame captured{nullptr};unsigned frames=0;
        {std::lock_guard<std::mutex> lock(mutex);accepting=false;captured=latest;latest=nullptr;frames=count;}
        subscription.revoke();session.Close();
        if (waited!=WAIT_OBJECT_0) throw std::runtime_error("No fresh game frame arrived before timeout");
        if (!captured) throw std::runtime_error("Capture produced no frame");
        verify(window,pid,process.value,ticks);
        RECT after{};check_hresult(DwmGetWindowAttribute(window,DWMWA_EXTENDED_FRAME_BOUNDS,&after,sizeof(after)));
        RECT afterClient{};GetClientRect(window,&afterClient);
        POINT afterOrigin{0,0};ClientToScreen(window,&afterOrigin);
        if (!EqualRect(&before,&after) || !EqualRect(&client,&afterClient) || origin.x!=afterOrigin.x || origin.y!=afterOrigin.y)
            throw std::runtime_error("Game window moved or resized during capture; capture again after placement");
        auto size=captured.ContentSize();
        if (size.Width!=before.right-before.left || size.Height!=before.bottom-before.top)
            throw std::runtime_error("Capture/window scale mismatch; refusing an uncertain crop");
        RECT crop{origin.x-before.left,origin.y-before.top,origin.x-before.left+width,origin.y-before.top+height};
        png(device.get(),context.get(),captured,crop,argv[5]);captured.Close();pool.Close();
        std::cout<<"{\"width\":"<<width<<",\"height\":"<<height<<",\"frames\":"<<frames
                 <<",\"backend\":\"windows-graphics-capture-window\",\"clientOnly\":true}"<<std::endl;
        return 0;
    } catch (hresult_error const& e) { std::wcerr<<e.message().c_str()<<std::endl;return 2; }
      catch (std::exception const& e) { std::cerr<<e.what()<<std::endl;return 2; }
}
