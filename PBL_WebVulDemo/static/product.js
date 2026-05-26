const search = new URLSearchParams(window.location.search).get("search");

if (search) {
    const p = document.getElementById("search-result");
    if (p) {
        p.innerHTML = "Kết quả tìm kiếm cho: " + search;
    }
}
