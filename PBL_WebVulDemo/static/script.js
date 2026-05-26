const urlParams = new URLSearchParams(window.location.search);
const searchQuery = urlParams.get('search');

if (searchQuery) {
    const output = document.getElementById('search-result');
    output.innerHTML = `Kết quả tìm kiếm cho: ${searchQuery}`;
}
