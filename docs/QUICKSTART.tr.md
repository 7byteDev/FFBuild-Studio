# Hızlı başlangıç

~~~bash
chmod +x install.sh ffbuild
./install.sh
~~~

Dil seçimi: İngilizce (varsayılan), Almanca veya Türkçe. Eksik gereksinimler için kurulum onayı verin. Docker ve Buildx kontrolünden sonra sürümü (8.0+), hedef işletim sistemini, mimariyi, derleme profilini, static/shared ve isteğe bağlı özel adı seçebilirsiniz.

~~~bash
./ffbuild --lang tr sync
./ffbuild --lang tr versions
./ffbuild --lang tr audit --version 8.1 --profile full
./ffbuild --lang tr --yes build --version 8.1 --profile full --name medusa-ffmpeg
~~~

--name verilmezse orijinal BtbN arşiv adları korunur.

**Alpha:** 47 ek Full özelliği ve GPU gereksinimleri zorunlu doğrulama kapsamındadır. Eksik veya uyumsuz BtbN tarifleri başarılı gösterilmez. Gerçek Docker ve tüm hedef platform derlemelerinin doğrulaması henüz tamamlanmamıştır. Bkz. [CAPABILITIES.md](CAPABILITIES.md), [OVERLAYS.md](OVERLAYS.md), [ROADMAP.md](ROADMAP.md).
