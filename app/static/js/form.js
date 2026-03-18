document.addEventListener('DOMContentLoaded', function() {
    const returnSameRadios = document.querySelectorAll('input[name="return_to_same_location"]');
    const dropOffGroup = document.getElementById('dropOffGroup');
    const dropOffInput = document.getElementById('drop_off_location');
    const form = document.getElementById('searchForm');
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const submitBtn = document.getElementById('submitBtn');

    // Toggle drop-off visibility
    returnSameRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            if (this.value === 'true') {
                dropOffGroup.style.display = 'none';
                dropOffInput.removeAttribute('required');
            } else {
                dropOffGroup.style.display = 'block';
                dropOffInput.setAttribute('required', 'required');
            }
        });
    });

    // Set minimum date to today
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('pickup_date').setAttribute('min', today);

    // Form submission
    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const formData = new FormData(form);
        const data = {
            pick_up_location: formData.get('pick_up_location'),
            return_to_same_location: formData.get('return_to_same_location') === 'true',
            drop_off_location: formData.get('drop_off_location'),
            pickup_date: formData.get('pickup_date'),
            pickup_time: formData.get('pickup_time'),
            email: formData.get('email')
        };

        submitBtn.disabled = true;
        loading.style.display = 'block';
        results.innerHTML = '';

        try {
            const response = await fetch('/api/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (result.success && result.listings.length > 0) {
                result.listings.forEach(listing => {
                    const div = document.createElement('div');
                    div.className = 'listing';
                    div.innerHTML = `
                        <h3>${listing.provider_name} - ${listing.vehicle_class}</h3>
                        <p class="price">$${listing.total_price.toFixed(2)}</p>
                        ${listing.vendor_data ? `
                            <p>Clearance: ${listing.vendor_data.clearance || 'N/A'}</p>
                            <p>Interior: ${listing.vendor_data.interior_length || 'N/A'} x ${listing.vendor_data.interior_width || 'N/A'} x ${listing.vendor_data.interior_height || 'N/A'}</p>
                            <p>EZ Load Ramp: ${listing.vendor_data.has_ez_load_ramp ? 'Yes' : 'No'}</p>
                        ` : ''}
                    `;
                    results.appendChild(div);
                });
            } else if (result.error) {
                results.innerHTML = `<p style="color: red;">Error: ${result.error}</p>`;
            } else {
                results.innerHTML = '<p>No trucks found.</p>';
            }
        } catch (err) {
            results.innerHTML = `<p style="color: red;">Error: ${err.message}</p>`;
        } finally {
            submitBtn.disabled = false;
            loading.style.display = 'none';
        }
    });
});
