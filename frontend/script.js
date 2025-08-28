document.addEventListener('DOMContentLoaded', () => {
    // --- Configuration ---
    const API_BASE_URL = 'http://127.0.0.1:8000';

    // --- DOM Elements ---
    const searchForm = document.getElementById('search-form');
    const searchInput = document.getElementById('search-input');
    const resultsContainer = document.getElementById('results-container');
    const loader = document.getElementById('loader');

    const searchView = document.getElementById('search-view');
    const detailView = document.getElementById('detail-view');
    const patentDetailsContainer = document.getElementById('patent-details');
    const backButton = document.getElementById('back-button');

    // --- Functions ---
    const showLoader = (show) => {
        loader.classList.toggle('hidden', !show);
    };

    const displayResults = (patents) => {
        resultsContainer.innerHTML = ''; // Clear previous results
        if (!patents || patents.length === 0) {
            resultsContainer.innerHTML = '<p>No results found.</p>';
            return;
        }

        patents.forEach(patent => {
            const item = document.createElement('div');
            item.className = 'result-item';
            // Store the publication number in a data attribute
            item.dataset.pubNo = patent.publication_number; 
            
            item.innerHTML = `
                <h3>${patent.title || 'No Title Available'}</h3>
                <p><strong>Publication No:</strong> ${patent.publication_number}</p>
                <p><strong>Assignees:</strong> ${patent.assignees?.join(', ') || 'N/A'}</p>
            `;
            resultsContainer.appendChild(item);
        });
    };

    const displayPatentDetail = (patent) => {
        patentDetailsContainer.innerHTML = `
            <h2>${patent.title || 'No Title Available'}</h2>
            <p><strong>Publication Number:</strong> ${patent.publication_number}</p>
            <p><strong>Publication Date:</strong> ${patent.publication_date ? new Date(patent.publication_date).toLocaleDateString() : 'N/A'}</p>
            
            <h3>Inventors</h3>
            <ul>${patent.inventors?.map(i => `<li>${i}</li>`).join('') || '<li>N/A</li>'}</ul>
            
            <h3>Assignees</h3>
            <ul>${patent.assignees?.map(a => `<li>${a}</li>`).join('') || '<li>N/A</li>'}</ul>

            <h3>Abstract</h3>
            <p>${patent.abstract || 'Not available.'}</p>

            <h3>Claims</h3>
            <p>${patent.claims || 'Not available.'}</p>
        `;
        // Switch views
        searchView.classList.add('hidden');
        detailView.classList.remove('hidden');
    };

    // --- Event Listeners ---
    searchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const query = searchInput.value.trim();
        if (!query) return;

        showLoader(true);
        resultsContainer.innerHTML = '';
        try {
            const response = await fetch(`${API_BASE_URL}/search?query=${encodeURIComponent(query)}&limit=25`);
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            const data = await response.json();
            displayResults(data);
        } catch (error) {
            console.error('Search failed:', error);
            resultsContainer.innerHTML = '<p>Error fetching search results. Please try again later.</p>';
        } finally {
            showLoader(false);
        }
    });

    resultsContainer.addEventListener('click', async (e) => {
        // Use event delegation to find the clicked result item
        const resultItem = e.target.closest('.result-item');
        if (!resultItem) return;

        const pubNo = resultItem.dataset.pubNo;
        showLoader(true);
        try {
            const response = await fetch(`${API_BASE_URL}/patent/${pubNo}`);
            if (!response.ok) {
                if (response.status === 404) {
                    alert('Patent details not found.');
                } else {
                    throw new Error('Network response was not ok');
                }
                return;
            }
            const data = await response.json();
            displayPatentDetail(data);
        } catch (error) {
            console.error('Failed to fetch patent details:', error);
            alert('Error fetching patent details.');
        } finally {
            showLoader(false);
        }
    });

    backButton.addEventListener('click', () => {
        detailView.classList.add('hidden');
        searchView.classList.remove('hidden');
    });
});